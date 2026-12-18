# -*- coding: utf-8 -*-
"""
UIA 封装模块的单元测试（平台无关，Linux/Windows 均可运行）。

重点回归 v1.2.6 之前的致命 Bug：
    uiautomation 库的 WalkControl() 是生成器，yield 的是 (control, depth) 元组，
    而非 control 本身。早期代码写成 `for c in WalkControl(...)` 直接取 c 的属性，
    导致 c 是元组、属性访问抛 AttributeError 被外层 except 吞掉，扫描永远为空，
    表现为「检测不到任何控件 / 菜单项（无）」。

这里用 mock 出「yield 元组」的真实库行为，验证解包修复正确。
"""
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vpet import uia_client  # noqa: E402


class FakeControl:
    """模拟 uiautomation.Control 的最小接口。"""

    def __init__(self, type_name, name="", automation_id="", role=None, children=None,
                 process_id=None):
        self.ControlTypeName = type_name
        self._name = name
        self.AutomationId = automation_id
        self._role = role
        self._children = children or []
        self._process_id = process_id

    @property
    def Name(self):
        return self._name

    @property
    def ProcessId(self):
        return self._process_id

    def GetLegacyIAccessiblePattern(self):
        if self._role is None:
            return None
        return types.SimpleNamespace(Role=self._role, Name=self._name)

    def GetChildren(self):
        return self._children


def _make_fake_auto(root_children):
    """构造假的 uiautomation 模块，WalkControl 严格模拟真实库 yield (control, depth)。"""
    fake_auto = types.ModuleType("uiautomation")

    def fake_walk(control, includeTop=False, maxDepth=0xFFFFFFFF):
        if includeTop:
            yield (control, 0)  # 关键：元组，而非 control
        stack = [(c, 1) for c in reversed(getattr(control, "_children", []))]
        while stack:
            c, d = stack.pop()
            yield (c, d)
            for cc in reversed(getattr(c, "_children", [])):
                stack.append((cc, d + 1))

    fake_auto.WalkControl = fake_walk
    fake_auto.GetRootControl = lambda: FakeControl("RootControl", children=root_children)
    return fake_auto


def _patch(monkey, root_children, pids):
    sys.modules["uiautomation"] = _make_fake_auto(root_children)
    monkey.setattr(uia_client, "get_process_pids", lambda name: pids)


class TestWalkUnpack(unittest.TestCase):
    def test_walk_yields_controls_not_tuples(self):
        """walk() 必须产出控件本身，而不是 (control, depth) 元组。"""
        sys.modules["uiautomation"] = _make_fake_auto([])
        root = FakeControl("PaneControl", children=[
            FakeControl("MenuItemControl", "投喂"),
            FakeControl("ButtonControl", "购买"),
        ])
        out = list(uia_client.walk(root))
        self.assertEqual(len(out), 2)
        for item in out:
            self.assertIsInstance(item, FakeControl, "walk() 产出了元组而非控件")
            self.assertFalse(isinstance(item, tuple))


class TestScanMenuUnpack(unittest.TestCase):
    def setUp(self):
        self.patcher = unittest.mock.patch.object if hasattr(unittest, "mock") else None

    def test_scan_menu_item_finds_by_uia_name(self):
        """解包正确时，_scan_menu_item 应能找到 UIA MenuItemControl 里的「投喂」。"""
        from unittest import mock
        top = FakeControl("WindowControl", process_id=999,
                          children=[FakeControl("MenuBarControl", children=[
                              FakeControl("MenuItemControl", "投喂"),
                              FakeControl("MenuItemControl", "互动"),
                          ])])
        with mock.patch.object(uia_client, "get_process_pids", return_value=[999]):
            sys.modules["uiautomation"] = _make_fake_auto([top])
            found = uia_client._scan_menu_item("x", "投喂")
            self.assertIsNotNone(found)
            self.assertEqual(found.Name, "投喂")

    def test_scan_menu_item_finds_by_msaa_role(self):
        """解包正确时，_scan_menu_item 应能找到 MSAA Role=MenuItem 的「投喂」。"""
        from unittest import mock
        # UIA 里 ControlType 异常（非 MenuItemControl），仅 MSAA 可读
        top = FakeControl("WindowControl", process_id=999,
                          children=[FakeControl("CustomControl", "投喂", role=0xC)])
        with mock.patch.object(uia_client, "get_process_pids", return_value=[999]):
            sys.modules["uiautomation"] = _make_fake_auto([top])
            found = uia_client._scan_menu_item("x", "投喂")
            self.assertIsNotNone(found)

    def test_scan_menu_item_returns_none_when_absent(self):
        """没有菜单项时应返回 None（而非抛异常或误报）。"""
        from unittest import mock
        top = FakeControl("WindowControl", process_id=999,
                          children=[FakeControl("ButtonControl", "其他")])
        with mock.patch.object(uia_client, "get_process_pids", return_value=[999]):
            sys.modules["uiautomation"] = _make_fake_auto([top])
            self.assertIsNone(uia_client._scan_menu_item("x", "投喂"))


if __name__ == "__main__":
    unittest.main()
