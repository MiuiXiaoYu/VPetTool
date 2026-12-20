# -*- coding: utf-8 -*-
"""
图像识别模块的单元测试（平台无关，可在 Linux / Windows 直接运行）。

验证点：
  1. 所有药品 / 导航模板能正常加载；
  2. 模板嵌入大图后能被正确匹配（含多尺度）；
  3. 无关图像上匹配不到（返回 None）。

运行：python -m unittest discover -s tests -v
"""
import os
import sys
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from vpet.vision import load_template, match_template, find_drug  # noqa: E402


def _to_gray(rgb):
    return (rgb[..., 0] * 0.299 + rgb[..., 1] * 0.587 + rgb[..., 2] * 0.114).astype(np.float32)


def _random_screen(w=1280, h=720, seed=42):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(h, w, 3), dtype=np.uint8)


def _embed_gray(screen, gray, cx, cy):
    """把灰度块 gray 嵌入 screen（RGB）中心 (cx, cy)，返回新 RGB 图。"""
    h, w = gray.shape
    g = _to_gray(screen)
    x0, y0 = cx - w // 2, cy - h // 2
    g[y0:y0 + h, x0:x0 + w] = gray
    return np.stack([g, g, g], -1).astype(np.uint8)


def _resize(gray, scale):
    h, w = gray.shape
    nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    return np.array(
        Image.fromarray(gray.astype(np.uint8)).resize((nw, nh), Image.BILINEAR),
        np.float32,
    )


class TestTemplateLoading(unittest.TestCase):
    def test_load_all_drugs(self):
        for name in config.DRUGS:
            p = os.path.join(config.DRUGS_DIR, name + ".png")
            tpl = load_template(p)
            self.assertGreater(tpl.h, 0)
            self.assertGreater(tpl.w, 0)

    def test_load_all_navigation(self):
        for f in os.listdir(config.NAV_DIR):
            if f.endswith(".png"):
                tpl = load_template(os.path.join(config.NAV_DIR, f))
                self.assertGreater(tpl.h, 0)


class TestMatchTemplate(unittest.TestCase):
    def setUp(self):
        self.screen = _random_screen()
        self.tpl = load_template(
            os.path.join(config.DRUGS_DIR, config.DRUGS[0] + ".png")
        )

    def test_match_found(self):
        cx, cy = 300, 200
        screen = _embed_gray(self.screen, self.tpl.gray, cx, cy)
        res = match_template(
            screen, self.tpl, config.MATCH_THRESHOLD,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNotNone(res)
        x, y, conf = res
        self.assertAlmostEqual(x, cx, delta=5)
        self.assertAlmostEqual(y, cy, delta=5)
        self.assertGreaterEqual(conf, config.MATCH_THRESHOLD)

    def test_match_scaled(self):
        big = _resize(self.tpl.gray, 1.2)
        cx, cy = 600, 350
        screen = _embed_gray(self.screen, big, cx, cy)
        res = match_template(
            screen, self.tpl, config.MATCH_THRESHOLD,
            scale_min=config.SCALE_MIN, scale_max=config.SCALE_MAX,
            scale_steps=config.SCALE_STEPS,
        )
        self.assertIsNotNone(res)
        x, y, _ = res
        self.assertAlmostEqual(x, cx, delta=8)
        self.assertAlmostEqual(y, cy, delta=8)

    def test_match_not_found(self):
        res = match_template(
            _random_screen(seed=7), self.tpl, config.MATCH_THRESHOLD,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNone(res)


class TestFindDrug(unittest.TestCase):
    def test_find_drug_by_name(self):
        name = config.DRUGS[3]  # 钙片
        tpl = load_template(os.path.join(config.DRUGS_DIR, name + ".png"))
        screen = _embed_gray(_random_screen(), tpl.gray, 500, 300)
        res = find_drug(
            screen, name, config.DRUGS_DIR, config.MATCH_THRESHOLD,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNotNone(res)
        x, y, _ = res
        self.assertAlmostEqual(x, 500, delta=5)
        self.assertAlmostEqual(y, 300, delta=5)


class TestMatchFlatRegion(unittest.TestCase):
    """回归：平坦区域（低方差窗口）的 NCC 不得产生假高置信度匹配。

    背景：NCC 在纯色/低纹理窗口上是 0/0 无定义，未加保护时会数值爆炸
    （置信度可到 9+，远超理论上限 1），掩盖真实匹配、导致模板匹配点错位置。
    """

    def test_flat_screen_no_false_high_confidence(self):
        """纯色屏幕上，匹配置信度必须在 [-1, 1] 内，不得爆表。"""
        tpl = load_template(os.path.join(config.NAV_DIR, "next_enabled.png"))
        flat = np.full((400, 600, 3), 240, dtype=np.uint8)
        res = match_template(
            flat, tpl, 0.0,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        if res is not None:
            _, _, conf = res
            self.assertLessEqual(conf, 1.0)
            self.assertGreaterEqual(conf, -1.0)

    def test_textured_target_beats_flat_background(self):
        """纹理目标（嵌入模板）应优先于纯色背景被选中，且置信度在合理范围。"""
        tpl = load_template(os.path.join(config.NAV_DIR, "next_enabled.png"))
        screen = np.full((400, 600, 3), 240, dtype=np.uint8)
        screen = _embed_gray(screen, tpl.gray, 300, 200)
        res = match_template(
            screen, tpl, 0.7,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNotNone(res)
        x, y, conf = res
        self.assertAlmostEqual(x, 300, delta=5)
        self.assertAlmostEqual(y, 200, delta=5)
        self.assertLessEqual(conf, 1.0)
        self.assertGreaterEqual(conf, -1.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
