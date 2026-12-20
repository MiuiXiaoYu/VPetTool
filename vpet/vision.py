# -*- coding: utf-8 -*-
"""
图像识别模块（平台无关，可在任意系统上单元测试）。

用 numpy（FFT 加速）+ Pillow 实现「归一化互相关（NCC）」模板匹配，
替代 OpenCV，以大幅减小打包体积（去掉约 45MB 的 cv2）。

特性：
  * 多尺度缩放匹配；
  * 透明像素用非透明区域灰度均值填充，零均值归一化后透明区域贡献为 0，
    等效于带掩码匹配。
"""
import os
from typing import Optional, Tuple

import numpy as np
from PIL import Image


class Template:
    """一个已加载的模板：灰度图（float32，透明区已填充均值）。"""

    def __init__(self, gray: np.ndarray, path: str):
        self.gray = gray
        self.path = path
        self.h, self.w = gray.shape

    @property
    def size(self) -> Tuple[int, int]:
        return (self.w, self.h)


def _to_gray(rgb: np.ndarray) -> np.ndarray:
    """(H, W, 3) uint8 RGB -> (H, W) float32 灰度（Rec.601 权重）。"""
    return (
        rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114
    ).astype(np.float32)


def load_template(path: str) -> Template:
    """从文件加载模板为灰度图；透明像素用非透明区域灰度均值填充。"""
    with Image.open(path) as img:
        img.load()
        if img.mode in ("RGBA", "LA", "PA"):
            arr = np.array(img)
            if img.mode == "RGBA":
                alpha = arr[..., 3]
                gray = _to_gray(arr[..., :3])
            else:  # LA / PA
                alpha = arr[..., 1]
                gray = arr[..., 0].astype(np.float32)
            opaque = alpha > 0
            if opaque.any():
                gray = gray.copy()
                gray[~opaque] = gray[opaque].mean()
        else:
            gray = np.array(img.convert("L"), dtype=np.float32)
    return Template(gray, path)


def _integral(img: np.ndarray) -> np.ndarray:
    """计算积分图，返回 (H+1, W+1) 数组，用于 O(1) 求任意窗口和。"""
    ii = np.zeros((img.shape[0] + 1, img.shape[1] + 1), dtype=np.float64)
    ii[1:, 1:] = np.cumsum(np.cumsum(img, axis=0), axis=1)
    return ii


def _window_sum(ii: np.ndarray, h: int, w: int) -> np.ndarray:
    """用积分图求所有 h×w 窗口的和，返回 (H-h+1, W-w+1)。"""
    return ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]


def match_template(
    screen: np.ndarray,
    template: Template,
    threshold: float,
    scale_min: float = 0.8,
    scale_max: float = 1.25,
    scale_steps: int = 9,
) -> Optional[Tuple[int, int, float]]:
    """
    在整屏 RGB 截图中查找模板，支持多尺度缩放。

    返回 (center_x, center_y, confidence) 或 None（未找到）。
    confidence 为归一化互相关系数（约 -1~1）。
    """
    screen_gray = _to_gray(screen)
    H, W = screen_gray.shape

    # 屏幕相关的预计算（多尺度间复用）
    ii = _integral(screen_gray)
    i2 = _integral(screen_gray * screen_gray)
    screen_fft = np.fft.fft2(screen_gray)

    best = None
    for scale in np.linspace(scale_min, scale_max, scale_steps):
        # 1) 缩放模板
        if abs(scale - 1.0) < 1e-6:
            tpl_gray = template.gray
        else:
            h0, w0 = template.gray.shape
            nw = max(1, int(round(w0 * scale)))
            nh = max(1, int(round(h0 * scale)))
            tpl_gray = np.array(
                Image.fromarray(template.gray.astype(np.uint8)).resize(
                    (nw, nh), Image.BILINEAR
                ),
                dtype=np.float32,
            )

        h, w = tpl_gray.shape
        if h > H or w > W:
            continue

        # 2) 模板零均值
        t = tpl_gray - tpl_gray.mean()
        tn = float(np.sqrt(np.sum(t * t)))
        if tn < 1e-9:
            continue

        # 3) 图像局部统计（复用积分图）：Σ(I-μI)² = ΣI² - (ΣI)²/n
        s = _window_sum(ii, h, w)
        s2 = _window_sum(i2, h, w)
        n = h * w
        sum_sq_dev = np.maximum(s2 - s * s / n, 0.0)

        # 4) 交叉相关 via FFT：R(x,y) = Σ I(x+i,y+j)·t(i,j)
        tpad = np.zeros((H, W), dtype=np.float64)
        tpad[:h, :w] = t
        r = np.fft.ifft2(screen_fft * np.conj(np.fft.fft2(tpad))).real
        r = r[: H - h + 1, : W - w + 1]

        # 5) 归一化相关系数
        denom = np.sqrt(sum_sq_dev) * tn
        # 平坦区域（窗口内灰度方差极小）的 NCC 是 0/0 无定义，会产生假高置信度
        # （例如纯色桌面背景上的分数能爆到 9+，掩盖真实匹配）。这类窗口直接判 0 分，
        # 只保留有足够纹理的区域参与匹配。灰度方差下限取 1.0 已足够区分纯色与按钮/图标。
        min_sum_sq_dev = 1.0 * n  # 等价于窗口内平均灰度方差 >= 1.0
        with np.errstate(divide="ignore", invalid="ignore"):
            score = np.where(sum_sq_dev > min_sum_sq_dev, r / denom, 0.0)
        idx = np.unravel_index(np.argmax(score), score.shape)
        conf = float(score[idx])
        if conf >= threshold and (best is None or conf > best[0]):
            x0, y0 = int(idx[1]), int(idx[0])
            best = (conf, x0 + w // 2, y0 + h // 2)

    if best is None:
        return None
    return (best[1], best[2], best[0])


def find_drug(
    screen: np.ndarray,
    drug_name: str,
    drugs_dir: str,
    threshold: float,
    **scale_kwargs,
) -> Optional[Tuple[int, int, float]]:
    """在截图中查找指定药品图标，返回 (x, y, confidence) 或 None。"""
    path = os.path.join(drugs_dir, drug_name + ".png")
    if not os.path.exists(path):
        raise FileNotFoundError(f"缺少药品图标: {path}")
    tpl = load_template(path)
    return match_template(screen, tpl, threshold, **scale_kwargs)
