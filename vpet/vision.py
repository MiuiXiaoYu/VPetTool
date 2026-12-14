# -*- coding: utf-8 -*-
"""
图像识别模块（平台无关，可在任意系统上单元测试）。

职责：在截图（numpy BGR 数组）中查找模板（PNG，支持 RGBA 透明通道），
返回匹配到的中心坐标与置信度。本模块不依赖 Windows，便于离线验证。
"""
import os
from typing import Optional, Tuple

import cv2
import numpy as np


class Template:
    """一个已加载的模板：彩色图 + 掩码（透明区域不参与匹配）。"""

    def __init__(self, bgr: np.ndarray, mask: Optional[np.ndarray], path: str):
        self.bgr = bgr
        self.mask = mask
        self.path = path
        self.h, self.w = bgr.shape[:2]

    @property
    def size(self) -> Tuple[int, int]:
        return (self.w, self.h)


def load_template(path: str) -> Template:
    """从文件加载模板。RGBA 图用 alpha 通道生成掩码，其余通道做 BGR。"""
    img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if img is None:
        raise FileNotFoundError(f"无法读取模板图片: {path}")
    if img.ndim == 3 and img.shape[2] == 4:
        bgr = img[:, :, :3]
        alpha = img[:, :, 3]
        # 透明（alpha=0）区域不参与匹配
        mask = np.where(alpha > 0, 255, 0).astype(np.uint8)
    else:
        bgr = img[:, :, :3]
        mask = None
    return Template(bgr, mask, path)


def match_template(
    screen_bgr: np.ndarray,
    template: Template,
    threshold: float,
    scale_min: float = 0.8,
    scale_max: float = 1.25,
    scale_steps: int = 9,
) -> Optional[Tuple[int, int, float]]:
    """
    在整屏截图中查找模板，支持多尺度缩放。

    返回 (center_x, center_y, confidence) 或 None（未找到）。
    """
    screen_h, screen_w = screen_bgr.shape[:2]
    scales = np.linspace(scale_min, scale_max, scale_steps)

    best = None  # (confidence, x, y)
    for scale in scales:
        if abs(scale - 1.0) < 1e-6:
            tpl_bgr, tpl_mask = template.bgr, template.mask
        else:
            tpl_bgr = cv2.resize(
                template.bgr, None, fx=scale, fy=scale,
                interpolation=cv2.INTER_AREA if scale < 1.0 else cv2.INTER_LINEAR,
            )
            tpl_mask = None
            if template.mask is not None:
                tpl_mask = cv2.resize(
                    template.mask, None, fx=scale, fy=scale,
                    interpolation=cv2.INTER_NEAREST,
                )

        th, tw = tpl_bgr.shape[:2]
        # 模板比截图还大则跳过
        if th > screen_h or tw > screen_w:
            continue

        try:
            if tpl_mask is not None:
                res = cv2.matchTemplate(
                    screen_bgr, tpl_bgr, cv2.TM_CCORR_NORMED, mask=tpl_mask
                )
            else:
                res = cv2.matchTemplate(screen_bgr, tpl_bgr, cv2.TM_CCOEFF_NORMED)
        except cv2.error:
            # 某些 OpenCV 版本对 mask 支持不完整，降级为不带 mask
            res = cv2.matchTemplate(screen_bgr, tpl_bgr, cv2.TM_CCOEFF_NORMED)

        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if max_val >= threshold:
            cx = max_loc[0] + tw // 2
            cy = max_loc[1] + th // 2
            if best is None or max_val > best[0]:
                best = (max_val, cx, cy)

    if best is None:
        return None
    return (best[1], best[2], best[0])


def find_drug(
    screen_bgr: np.ndarray,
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
    return match_template(screen_bgr, tpl, threshold, **scale_kwargs)
