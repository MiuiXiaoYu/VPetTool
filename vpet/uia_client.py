# -*- coding: utf-8 -*-
"""
UI Automation（UIA）封装（Windows 专属，依赖 uiautomation 库）。

职责：定位 VPet 的 WPF 窗口与控件（AutomationId / Name），并转成真实鼠标点击。
之所以"定位后转真实点击"，是因为 WPF 菜单的展开依赖鼠标悬停/点击事件，
直接调用 UIA Invoke 无法可靠展开子菜单。
"""
import logging
import time
from typing import List, Optional

log = logging.getLogger("vpet.uia")


class UIAError(RuntimeError):
    """UIA 定位 / 操作失败。"""


def _auto():
    # Windows COM 是线程相关的：每个线程首次使用前必须先 CoInitialize。
    # GUI 模式下业务操作跑在后台线程，若跳过这步，comtypes 会抛
    # 0x800401F0「尚未调用 CoInitialize」。comtypes.CoInitialize() 幂等，重复调用安全。
    try:
        import comtypes

        comtypes.CoInitialize()
    except (ImportError, OSError):
        # ImportError：非 Windows 或缺 comtypes；OSError：COM 初始化 HRESULT 失败。
        # 均忽略，交给后续 uiautomation 调用自行报出更具体的错误。
        pass

    import uiautomation as auto

    return auto


def _matches_name(control, name: str) -> bool:
    """控件名称精确匹配：先比对 UIA Name，再回退到 MSAA(LegacyIAccessible) acc-name。

    VPet 的工具栏菜单项（投喂/互动等）经自定义样式渲染，UIA 的 Name 可能为空，
    仅 LegacyIAccessible(acc-name) 可读；这与影刀元素库对「投喂/互动」走 acc 框架一致。
    """
    try:
        if (control.Name or "").strip() == name:
            return True
    except Exception:
        pass
    try:
        legacy = control.GetLegacyIAccessiblePattern()
        if legacy is not None and (legacy.Name or "").strip() == name:
            return True
    except Exception:
        pass
    return False


def get_process_pids(process_name: str) -> List[int]:
    """返回指定进程名（不含 .exe）的所有 PID。"""
    import psutil

    return [p.info["pid"] for p in psutil.process_iter(["pid", "name"])
            if p.info["name"] and p.info["name"].lower() == process_name.lower() + ".exe"]


def find_main_window(process_name: str, title: str) -> object:
    """查找 VPet 主窗口。按进程名 + 窗口标题双重匹配。"""
    auto = _auto()
    pids = get_process_pids(process_name)
    root = auto.GetRootControl()
    for w in root.GetChildren():
        if not hasattr(w, "ProcessId"):
            continue
        try:
            pid = w.ProcessId
        except Exception:
            continue
        name = ""
        try:
            name = w.Name or ""
        except Exception:
            pass
        if pids and pid in pids and name == title:
            return w
    # 兜底：仅按标题匹配
    for w in root.GetChildren():
        try:
            if (w.Name or "") == title:
                return w
        except Exception:
            continue
    raise UIAError(f"未找到 VPet 主窗口（进程 {process_name}，标题 {title}）。请确认 VPet 已启动。")


def find_window(title_contains: str, process_name: Optional[str] = None) -> object:
    """查找标题包含指定子串的窗口（如"更好买"、"工作面板"）。"""
    auto = _auto()
    pids = get_process_pids(process_name) if process_name else []
    root = auto.GetRootControl()
    for w in root.GetChildren():
        try:
            name = w.Name or ""
        except Exception:
            continue
        if title_contains in name:
            if not pids:
                return w
            try:
                if w.ProcessId in pids:
                    return w
            except Exception:
                continue
    raise UIAError(f"未找到标题包含 '{title_contains}' 的窗口。")


def walk(control) -> object:
    """遍历控件及其所有后代（生成器，仅产出控件本身，忽略深度）。

    注意：uiautomation 的 WalkControl() yield 的是 (control, depth) 元组，
    必须解包取第 0 个元素，否则拿到的是元组而非控件，后续 .ControlTypeName 等
    属性访问会抛 AttributeError 被外层吞掉，导致扫描永远为空。
    """
    auto = _auto()
    for c, _depth in auto.WalkControl(control, includeTop=False):
        yield c


def find_control(
    parent,
    control_type: str,
    name: Optional[str] = None,
    automation_id: Optional[str] = None,
    timeout: float = 15.0,
):
    """
    在 parent 下查找控件，按 ControlType + Name/AutomationId 精确匹配，带超时轮询。

    这里用「遍历 + 精确匹配」而非库的正则条件，避免 `Name="工作"` 误匹配到
    「工作面板」等前缀相同的控件。
    control_type: 'ButtonControl' / 'MenuItemControl' / 'ComboBoxControl' / 'ListItemControl' 等。
    """
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        try:
            for c in walk(parent):
                try:
                    if c.ControlTypeName != control_type:
                        continue
                    if name is not None and not _matches_name(c, name):
                        continue
                    if automation_id is not None and (c.AutomationId or "").strip() != automation_id:
                        continue
                    return c
                except Exception:
                    continue
        except Exception as e:  # noqa: BLE001
            last_err = e
        time.sleep(0.3)
    raise UIAError(
        f"未找到控件 {control_type}(name={name}, id={automation_id})。最后错误: {last_err}"
    )


def control_exists(
    parent,
    control_type: str,
    name: Optional[str] = None,
    automation_id: Optional[str] = None,
) -> bool:
    """立即检查控件是否存在（不等待），用于判断界面状态。"""
    try:
        for c in walk(parent):
            try:
                if c.ControlTypeName != control_type:
                    continue
                if name is not None and not _matches_name(c, name):
                    continue
                if automation_id is not None and (c.AutomationId or "").strip() != automation_id:
                    continue
                return True
            except Exception:
                continue
    except Exception:  # noqa: BLE001
        return False
    return False


def wait_control(parent, control_type: str, name=None, automation_id=None, timeout=1.0) -> bool:
    """在 timeout 内轮询等待控件出现，返回是否找到（不抛异常，用于判断界面状态）。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if control_exists(parent, control_type, name=name, automation_id=automation_id):
            return True
        time.sleep(0.15)
    return False


def _scan_process(process_name, control_type, name, automation_id):
    """单次扫描目标进程的全部顶层窗口，返回匹配控件或 None。"""
    auto = _auto()
    pids = get_process_pids(process_name)
    root = auto.GetRootControl()
    for top in root.GetChildren():
        try:
            if top.ProcessId not in pids:
                continue
        except Exception:
            continue
        for c, _depth in auto.WalkControl(top, includeTop=True):
            try:
                if c.ControlTypeName != control_type:
                    continue
                if name is not None and not _matches_name(c, name):
                    continue
                if automation_id is not None and (c.AutomationId or "").strip() != automation_id:
                    continue
                return c
            except Exception:
                continue
    return None


def find_control_anywhere(
    process_name: str,
    control_type: str,
    name: Optional[str] = None,
    automation_id: Optional[str] = None,
    timeout: float = 15.0,
):
    """
    在目标进程的所有顶层窗口中查找控件，带超时轮询。

    与 find_control 的区别：WPF 的 MenuItem 子菜单 / ComboBox 下拉等展开后是独立的
    Popup 顶层窗口，不在主窗口子树内。这里遍历该进程的全部顶层窗口（主窗口 + 各类弹窗），
    避免「药品」「工作」等子菜单项在主窗口下找不到。
    """
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        try:
            c = _scan_process(process_name, control_type, name, automation_id)
            if c is not None:
                return c
        except Exception as e:  # noqa: BLE001
            last_err = e
        time.sleep(0.3)
    raise UIAError(
        f"未找到控件 {control_type}(name={name}, id={automation_id})。最后错误: {last_err}"
    )


def control_exists_anywhere(process_name, control_type, name=None, automation_id=None) -> bool:
    """立即检查控件是否存在于目标进程任一顶层窗口（不等待，不抛异常）。"""
    try:
        return _scan_process(process_name, control_type, name, automation_id) is not None
    except Exception:  # noqa: BLE001
        return False


def wait_control_anywhere(process_name, control_type, name=None, automation_id=None, timeout=1.0) -> bool:
    """在 timeout 内轮询等待控件出现于目标进程任一窗口，返回是否找到（不抛异常）。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if control_exists_anywhere(process_name, control_type, name=name, automation_id=automation_id):
            return True
        time.sleep(0.15)
    return False


def _scan_menu_item(process_name: str, name: str):
    """
    单次扫描：在目标进程全部顶层窗口中查找指定名称的菜单项。

    【性能关键】只对 MenuItemControl 做名称匹配。_matches_name 内部已经会按需查询
    MSAA(LegacyIAccessible) 的 acc-name 兜底——VPet 工具栏顶级菜单项（投喂/互动）
    经自定义样式渲染后 UIA 的 Name 可能为空，但 ControlType 仍是 MenuItemControl
    （v1.2.8 实测日志「点击控件 MenuItemControl(投喂)」可证），因此名称匹配一条路径
    即可覆盖。

    绝不能对每个控件都调用 GetLegacyIAccessiblePattern()：那是跨进程 COM 调用，
    VPet 主窗口控件树有数百节点，逐个查 MSAA 会把单次扫描拖慢到 2 秒以上，
    导致 open_toolbar 在 2.5s 检测超时内扫不完 → 误判工具栏未弹出 → 再次右键把
    刚展开的工具栏 toggle 回隐藏，表现为「唤不出菜单栏」。
    """
    auto = _auto()
    pids = get_process_pids(process_name)
    root = auto.GetRootControl()
    for top in root.GetChildren():
        try:
            if top.ProcessId not in pids:
                continue
        except Exception:
            continue
        for c, _depth in auto.WalkControl(top, includeTop=True):
            try:
                if c.ControlTypeName == "MenuItemControl" and _matches_name(c, name):
                    return c
            except Exception:
                continue
    return None


def find_menu_item(process_name: str, name: str, timeout: float = 15.0):
    """在目标进程所有顶层窗口中查找菜单项（带超时轮询，UIA + MSAA 双通道合并遍历）。"""
    deadline = time.time() + timeout
    last_err = None
    while time.time() < deadline:
        try:
            c = _scan_menu_item(process_name, name)
            if c is not None:
                return c
        except Exception as e:  # noqa: BLE001
            last_err = e
        time.sleep(0.3)
    raise UIAError(f"未找到菜单项 {name}。最后错误: {last_err}")


def menu_item_exists(process_name: str, name: str) -> bool:
    """立即检测菜单项是否存在（UIA + MSAA 双通道，不抛异常）。"""
    try:
        return _scan_menu_item(process_name, name) is not None
    except Exception:  # noqa: BLE001
        return False


def wait_menu_item(process_name: str, name: str, timeout: float = 1.0) -> bool:
    """在 timeout 内轮询等待菜单项出现，返回是否找到（不抛异常）。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if menu_item_exists(process_name, name):
            return True
        time.sleep(0.15)
    return False


def list_menu_items(process_name: str) -> List[str]:
    """列出目标进程当前所有可识别的菜单项名称（UIA + MSAA），用于失败诊断。"""
    auto = _auto()
    pids = get_process_pids(process_name)
    result: List[str] = []
    try:
        root = auto.GetRootControl()
        for top in root.GetChildren():
            try:
                if top.ProcessId not in pids:
                    continue
            except Exception:
                continue
            for c, _depth in auto.WalkControl(top, includeTop=True):
                try:
                    # 只对 MenuItemControl 查询 MSAA acc-name，避免对全树每个控件
                    # 做跨进程 COM 调用拖慢诊断（与 _scan_menu_item 同理）。
                    if c.ControlTypeName != "MenuItemControl":
                        continue
                    n = (c.Name or "").strip()
                    if n and n not in result:
                        result.append("UIA:" + n)
                    legacy = c.GetLegacyIAccessiblePattern()
                    if legacy is not None:
                        n = (legacy.Name or "").strip()
                        if n and ("MSAA:" + n) not in result:
                            result.append("MSAA:" + n)
                except Exception:
                    continue
    except Exception:  # noqa: BLE001
        pass
    return result


def dump_tree(process_name: str, max_nodes: int = 300) -> List[str]:
    """导出目标进程的控件树概要（Type=Name），用于失败诊断定位菜单暴露方式。"""
    auto = _auto()
    pids = get_process_pids(process_name)
    result: List[str] = []
    try:
        root = auto.GetRootControl()
        for top in root.GetChildren():
            try:
                if top.ProcessId not in pids:
                    continue
            except Exception:
                continue
            for c, _depth in auto.WalkControl(top, includeTop=True):
                if len(result) >= max_nodes:
                    break
                try:
                    ct = c.ControlTypeName or "?"
                    name = (c.Name or "").strip()
                    role = ""
                    # 只对菜单类控件查询 MSAA Role，避免全树逐控件 COM 调用拖慢诊断。
                    if ct in ("MenuControl", "MenuItemControl"):
                        try:
                            legacy = c.GetLegacyIAccessiblePattern()
                            if legacy is not None and legacy.Role:
                                role = f" role=0x{legacy.Role:X}"
                        except Exception:
                            pass
                    if name or role or ct in ("MenuControl", "MenuItemControl"):
                        result.append(f"{ct}{role}:{name}")
                except Exception:
                    continue
    except Exception:  # noqa: BLE001
        pass
    return result


def find_all_by_name(parent, control_type: str, name: str) -> List[object]:
    """在 parent 下查找所有 Name 精确匹配指定文本的控件（如商店里所有"购买"按钮）。"""
    result = []
    for c in walk(parent):
        try:
            if c.ControlTypeName == _control_type_key(control_type):
                if (c.Name or "").strip() == name:
                    result.append(c)
        except Exception:
            continue
    return result


def _control_type_key(control_type: str) -> str:
    """把 'ButtonControl' 映射为 UIA ControlTypeName（如 'ButtonControl'）。"""
    # uiautomation 库的 ControlTypeName 即去掉 Control 后缀前一致，直接返回即可
    return control_type


def _text_center(control, target_name: Optional[str] = None):
    """在控件后代中找文本元素，返回其矩形中心 (x, y) 或 None。

    影刀元素库显示：VPet 菜单项（投喂/药品/工作…）都是 MenuItem 下挂一个
    Text/StaticText 子元素。菜单项本身经自定义样式渲染，其 BoundingRectangle 可能
    覆盖整段菜单栏，中心点会点偏；而文本子元素的矩形精确覆盖文字，是最可靠的点击目标。
    """
    auto = _auto()
    best = None
    try:
        for c, _depth in auto.WalkControl(control, includeTop=False):
            try:
                if c.ControlTypeName not in ("TextControl", "EditControl"):
                    continue
                nm = (c.Name or "").strip()
                if target_name is not None and nm != target_name:
                    continue
                r = c.BoundingRectangle
                w, h = r.width(), r.height()
                if w <= 0 or h <= 0:
                    continue
                area = w * h
                # 取面积最小的文本元素（更贴近菜单项本身，避免整段文本块）
                if best is None or area < best[0]:
                    best = (area, int(r.xcenter()), int(r.ycenter()))
            except Exception:
                continue
    except Exception:  # noqa: BLE001
        pass
    return (best[1], best[2]) if best else None


def _best_click_point(control, target_name: Optional[str] = None):
    """返回控件的最佳点击坐标 (x, y)。

    优先级：① 文本子元素中心（最精确）→ ② GetClickablePoint（注意库返回三元组
    (x, y, gotClickable)）→ ③ 控件自身 BoundingRectangle 中心。
    """
    pt = _text_center(control, target_name)
    if pt is not None:
        return pt
    try:
        x, y, got = control.GetClickablePoint()
        if got and x > 0 and y > 0:
            return int(x), int(y)
    except Exception:  # noqa: BLE001
        pass
    try:
        r = control.BoundingRectangle
        return int(r.xcenter()), int(r.ycenter())
    except Exception:  # noqa: BLE001
        return 0, 0


def click_control(control, button: str = "left", activate: bool = True,
                  target_name: Optional[str] = None) -> None:
    """把 UIA 控件转成真实鼠标点击。

    activate=False 用于菜单项：菜单/子菜单是已展开的瞬时弹窗，此时若再 SetForegroundWindow
    反而可能使其失焦收起，故直接按屏幕坐标点击即可（窗口在 open_toolbar 阶段已置前）。
    target_name：菜单项名称，用于优先定位其文本子元素获得精确点击坐标。
    """
    from .screen import click

    if activate:
        # 先激活控件所在窗口：被遮挡/最小化时，直接点屏幕坐标会点空或点错窗口
        activate_window(control)

    x, y = _best_click_point(control, target_name)
    try:
        ct = control.ControlTypeName
    except Exception:  # noqa: BLE001
        ct = "?"
    log.info("点击控件 %s(%s) @(%d, %d)", ct, target_name or "", x, y)
    click(int(x), int(y), button=button)


def get_rect(control):
    """返回控件的屏幕矩形 (left, top, right, bottom)。"""
    r = control.BoundingRectangle
    return (int(r.left), int(r.top), int(r.right), int(r.bottom))


def get_center(control):
    """返回控件矩形中心点 (x, y)。"""
    l, t, r, b = get_rect(control)
    return ((l + r) // 2, (t + b) // 2)


# ---------------------------------------------------------------------------
# 窗口激活（点击前把目标窗口还原并置前）
# ---------------------------------------------------------------------------
def activate_window(control) -> bool:
    """
    激活（还原并置前）控件所在的顶层窗口，确保后续点击落在该窗口上。

    uiautomation 的 SetActive() 内部走 SetForegroundWindow，当目标窗口不是当前
    前台时会被 Windows 拒绝（"前台进程非 python"限制）；因此额外用
    AttachThreadInput 把本线程附着到前台线程，绕过限制后再置前。
    """
    top = _top_level(control)
    if top is None:
        return False
    try:
        # 内部会：最小化→还原，不可见→显示，再 SetForegroundWindow
        top.SetActive(waitTime=0.1)
    except Exception as e:  # noqa: BLE001
        log.debug("SetActive 失败: %s", e)
    hwnd = _native_handle(top)
    if hwnd:
        _force_foreground(hwnd)
    return True


def _top_level(control):
    """取控件所在的顶层窗口；失败时回退为控件本身。"""
    try:
        top = control.GetTopLevelControl()
        return top if top is not None else control
    except Exception:  # noqa: BLE001
        return control


def _native_handle(control) -> int:
    """取控件原生窗口句柄 HWND；失败返回 0。"""
    try:
        h = control.NativeWindowHandle
        return int(h) if h else 0
    except Exception:  # noqa: BLE001
        return 0


def _force_foreground(hwnd: int) -> None:
    """用 AttachThreadInput + 模拟 Alt 键绕过 Windows 前台限制，把窗口置前。

    SetForegroundWindow 只在调用线程属于前台进程时才生效，否则被 Windows 静默拒绝。
    这里先用 AttachThreadInput 把本线程附着到前台线程取得前台权限；若仍失败，
    再模拟一次 Alt 键（公认可靠的解除前台锁定手段）后重试，最大化激活成功率。
    """
    try:
        import ctypes

        user32 = ctypes.windll.user32
        fg = user32.GetForegroundWindow()
        cur = user32.GetCurrentThreadId()
        fg_tid = user32.GetWindowThreadProcessId(fg, None)
        attached = False
        if fg_tid and fg_tid != cur:
            attached = bool(user32.AttachThreadInput(cur, fg_tid, True))
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            if attached:
                user32.AttachThreadInput(cur, fg_tid, False)
        # 兜底：若仍未成为前台（被前台锁定拒绝），模拟一次 Alt 键解除锁定后重试
        if user32.GetForegroundWindow() != hwnd:
            user32.keybd_event(0x12, 0, 0, 0)   # 按下 Alt
            user32.keybd_event(0x12, 0, 2, 0)   # 释放 Alt（KEYEVENTF_KEYUP）
            user32.SetForegroundWindow(hwnd)
    except Exception as e:  # noqa: BLE001
        log.debug("强制置前失败: %s", e)
