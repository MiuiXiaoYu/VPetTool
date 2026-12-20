# -*- coding: utf-8 -*-
"""
屏幕与输入模拟模块（Windows 专属，运行时才加载 pyautogui）。

封装截屏、鼠标移动/点击、键盘输入，供业务层调用。
截屏直接用 PIL（pyautogui.screenshot 返回 PIL Image），不再经过 OpenCV。
"""
import time
from typing import Optional, Tuple

import numpy as np


def _screenshot_rgb() -> np.ndarray:
    """截取全屏，返回 RGB numpy 数组 (H, W, 3) uint8。"""
    import pyautogui

    img = pyautogui.screenshot()  # PIL Image，RGB
    return np.array(img)


def find_on_screen(template, threshold, region=None, **scale_kwargs) -> Optional[Tuple[int, int, float]]:
    """对当前屏幕做一次模板匹配，返回 (x, y, confidence) 或 None。

    region: 可选搜索区域 (left, top, width, height)，把匹配限制在指定矩形内，
    既避免全屏搜索误命中相似图案，也显著加快速度。返回坐标仍是全屏坐标。
    """
    from .vision import match_template

    screen = _screenshot_rgb()
    if region is not None:
        left, top, width, height = region
        h, w = screen.shape[:2]
        # 边界保护：裁剪区超出屏幕时收缩
        left = max(0, int(left))
        top = max(0, int(top))
        width = min(int(width), w - left)
        height = min(int(height), h - top)
        if width <= 0 or height <= 0:
            return None
        sub = screen[top:top + height, left:left + width]
        r = match_template(sub, template, threshold, **scale_kwargs)
        if r is None:
            return None
        x, y, conf = r
        return (left + x, top + y, conf)
    return match_template(screen, template, threshold, **scale_kwargs)


def click(x: int, y: int, button: str = "left", clicks: int = 1, interval: float = 0.0):
    """模拟鼠标点击。button: 'left' / 'right' / 'middle'。"""
    import pyautogui

    pyautogui.click(x, y, button=button, clicks=clicks, interval=interval)


def move_to(x: int, y: int, duration: float = 0.2):
    """移动鼠标到指定位置。"""
    import pyautogui

    pyautogui.moveTo(x, y, duration=duration)


def right_click(x: int, y: int):
    """右键点击。"""
    click(x, y, button="right")


def save_screenshot(path: str) -> bool:
    """截取全屏并保存为 PNG，返回是否成功（用于失败诊断留证）。"""
    try:
        import pyautogui

        img = pyautogui.screenshot()
        img.save(path)
        return True
    except Exception:  # noqa: BLE001
        return False


def wait(seconds: float):
    """休眠（可读性封装）。"""
    time.sleep(seconds)
