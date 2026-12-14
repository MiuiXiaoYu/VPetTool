# -*- coding: utf-8 -*-
"""
屏幕与输入模拟模块（Windows 专属，运行时才加载 pyautogui）。

封装截屏、鼠标移动/点击、键盘输入，供业务层调用。
"""
import time
from typing import Optional, Tuple

import numpy as np


def _screenshot_bgr() -> np.ndarray:
    """截取全屏并转换为 BGR numpy 数组（供 OpenCV 匹配）。"""
    import pyautogui

    img = pyautogui.screenshot()  # PIL Image, RGB
    rgb = np.array(img)
    import cv2

    return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)


def find_on_screen(template, threshold, **scale_kwargs) -> Optional[Tuple[int, int, float]]:
    """对当前屏幕做一次模板匹配，返回 (x, y, confidence) 或 None。"""
    from .vision import match_template

    screen = _screenshot_bgr()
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


def wait(seconds: float):
    """休眠（可读性封装）。"""
    time.sleep(seconds)
