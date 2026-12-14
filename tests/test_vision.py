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

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config  # noqa: E402
from vpet.vision import load_template, match_template, find_drug  # noqa: E402


def _random_screen(w=1280, h=720, seed=42):
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, size=(h, w, 3), dtype=np.uint8)


def _embed(screen, template, x, y):
    """把模板的 BGR 内容写入 screen 的 (x, y) 位置（忽略透明）。"""
    th, tw = template.bgr.shape[:2]
    if template.mask is not None:
        region = screen[y:y + th, x:x + tw]
        m = template.mask[:, :, None].astype(bool)
        np.copyto(region, template.bgr, where=m)
    else:
        screen[y:y + th, x:x + tw] = template.bgr
    return screen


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
        _embed(self.screen, self.tpl, cx - self.tpl.w // 2, cy - self.tpl.h // 2)
        res = match_template(
            self.screen, self.tpl, config.MATCH_THRESHOLD,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNotNone(res)
        x, y, conf = res
        # 允许 ±5 像素误差
        self.assertAlmostEqual(x, cx, delta=5)
        self.assertAlmostEqual(y, cy, delta=5)
        self.assertGreaterEqual(conf, config.MATCH_THRESHOLD)

    def test_match_scaled(self):
        # 放大 1.2 倍嵌入，验证多尺度能命中
        scale = 1.2
        big = cv2.resize(self.tpl.bgr, None, fx=scale, fy=scale)
        cx, cy = 600, 350
        h, w = big.shape[:2]
        x0, y0 = cx - w // 2, cy - h // 2
        self.screen[y0:y0 + h, x0:x0 + w] = big
        res = match_template(
            self.screen, self.tpl, config.MATCH_THRESHOLD,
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
        screen = _random_screen()
        name = config.DRUGS[3]  # 钙片
        tpl = load_template(os.path.join(config.DRUGS_DIR, name + ".png"))
        cx, cy = 500, 300
        _embed(screen, tpl, cx - tpl.w // 2, cy - tpl.h // 2)
        res = find_drug(
            screen, name, config.DRUGS_DIR, config.MATCH_THRESHOLD,
            scale_min=1.0, scale_max=1.0, scale_steps=1,
        )
        self.assertIsNotNone(res)
        x, y, _ = res
        self.assertAlmostEqual(x, cx, delta=5)
        self.assertAlmostEqual(y, cy, delta=5)


if __name__ == "__main__":
    unittest.main(verbosity=2)
