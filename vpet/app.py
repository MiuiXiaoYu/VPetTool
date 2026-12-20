# -*- coding: utf-8 -*-
"""
VPet 业务操作层。

把影刀"桌宠文案"程序的功能，翻译成可直接执行的 Python 自动化：
  1. 吃药（服用已有药品，治疗生病）
  2. 买药（在"更好买"商店购买 8 种药品）
  3. 文案工作（打开工作面板，选择"文案"并开始工作，挂机赚钱）

交互采用「UIA 定位控件 + 真实鼠标点击」为主、「图像识别找图」为辅，
与影刀原逻辑（UIA + 找图）保持一致。
"""
import logging
import os
import threading

import config
from . import uia_client as uia
from .screen import wait, right_click, find_on_screen, save_screenshot
from .vision import load_template, find_drug

log = logging.getLogger("vpet")

# 停止信号：GUI 的"停止"按钮通过它中断 auto 循环。
STOP_EVENT = threading.Event()


def request_stop() -> None:
    """请求停止（供 GUI 停止按钮调用）。"""
    STOP_EVENT.set()


def reset_stop() -> None:
    """清除停止信号（每次启动新任务前调用）。"""
    STOP_EVENT.clear()


# ---------------------------------------------------------------------------
# 基础：定位窗口 / 打开工具栏
# ---------------------------------------------------------------------------
def ensure_vpet() -> object:
    """确认 VPet 正在运行，返回主窗口控件。"""
    return uia.find_main_window(config.PROCESS_NAME, config.MAIN_WINDOW_TITLE)


def open_toolbar(win=None) -> None:
    """
    确保桌宠工具栏已显示（幂等）。

    右键点击桌宠会切换工具栏显隐，因此先检测「投喂」菜单是否已出现，
    仅在未显示时才右键点击，避免重复调用把已展开的工具栏又收起来。
    """
    if win is None:
        win = ensure_vpet()
    # 关键：无论工具栏是否已显示，先把 VPet 主窗口置前。
    # VPet 桌宠不是置顶窗口时会被文件资源管理器等普通窗口遮挡；若不置前，
    # 后续对「投喂」等菜单项的点击会落到遮挡窗口上（子菜单不展开、还会误激活遮挡窗口）。
    uia.activate_window(win)
    # 工具栏顶级菜单项（投喂）在 UIA 里 ControlType 异常，只有 MSAA Role=MenuItem 可读
    # （影刀元素库对「投喂/互动」走 acc 框架即此原因）。用双通道检测，避免误判工具栏未显示。
    if uia.menu_item_exists(config.PROCESS_NAME, config.UIA_MENU_FEED):
        log.debug("工具栏已显示，跳过点击")
        return
    # 工具栏由 VPet 的 MainGrid 右键事件切换显隐，必须点中宠物身体（可见像素）才生效，
    # 点中窗口透明区域或身体之外则无效。这里按多个候选位置依次右键，命中即停。
    l, t, r, b = uia.get_rect(win)
    for rx, ry in config.TOOLBAR_CLICK_RATIOS:
        x = int(l + (r - l) * rx)
        y = int(t + (b - t) * ry)
        # 右键前先把桌宠窗口置前，避免被遮挡时点空
        uia.activate_window(win)
        log.info("右键点击桌宠打开工具栏 @(%d, %d)", x, y)
        right_click(x, y)
        # 等工具栏渲染完成再检测，避免「扫描早于渲染」漏掉刚展开的菜单项。
        wait(config.ACTION_DELAY)
        if uia.wait_menu_item(
            config.PROCESS_NAME, config.UIA_MENU_FEED,
            timeout=config.TOOLBAR_APPEAR_TIMEOUT,
        ):
            return
    # 所有候选位置均未唤出工具栏：可能窗口被遮挡、桌宠形态特殊，或菜单项暴露方式异常。
    # 留证：① 当前进程可识别菜单项 ② 完整控件树概要 ③ 全屏截图（供人工排查）。
    found = uia.list_menu_items(config.PROCESS_NAME)
    log.error("检测失败，当前进程可识别的菜单项: %s", found if found else "（无）")
    tree = uia.dump_tree(config.PROCESS_NAME)
    log.error("当前进程控件树概要（前 %d 项）: %s", len(tree), tree[:50])
    shot = os.path.join(os.getcwd(), "VPetTool_debug.png")
    if save_screenshot(shot):
        log.error("已保存失败现场截图: %s", shot)
    raise uia.UIAError(
        "右键点击后未检测到工具栏「%s」，请确认桌宠未被其他窗口遮挡，"
        "并检查 config.TOOLBAR_CLICK_RATIOS 是否命中宠物身体。失败现场截图见 %s"
        % (config.UIA_MENU_FEED, shot)
    )


def _click_menu(name: str, timeout: float = None, ensure_front: bool = False) -> None:
    """点击工具栏上的菜单项（按 Name 匹配；子菜单项可能在弹窗中，跨窗口 + UIA/MSAA 双通道查找）。

    ensure_front=True 用于顶层菜单项（投喂/互动）：它们位于 VPet 主窗口的工具栏上，
    点击前必须先把主窗口置前，否则被其他窗口遮挡时点击会落到遮挡窗口上。
    子菜单项（药品/工作）是在点击顶层菜单项后弹出的 Popup，此时 VPet 已在前台，
    无需重复置前（重复 SetForegroundWindow 反而可能使子菜单弹窗失焦收起）。
    """
    timeout = timeout or config.WAIT_TIMEOUT
    if ensure_front:
        win = ensure_vpet()
        log.info("点击前置前 VPet 主窗口")
        uia.activate_window(win)
        wait(config.ACTION_DELAY)
    menu = uia.find_menu_item(config.PROCESS_NAME, name, timeout=timeout)
    log.info("点击菜单项: %s", name)
    uia.click_control(menu, activate=False, target_name=name)
    wait(config.ACTION_DELAY)


# ---------------------------------------------------------------------------
# 商店 / 工作面板入口
# ---------------------------------------------------------------------------
def open_drug_shop() -> object:
    """打开"更好买"商店的药品分类，返回商店窗口控件。"""
    win = ensure_vpet()
    open_toolbar(win)
    _click_menu(config.UIA_MENU_FEED, ensure_front=True)   # 投喂（顶层，点击前置前）
    _click_menu(config.UIA_MENU_DRUG)                      # 药品（子菜单）
    shop = uia.find_window(config.SHOP_TITLE_CONTAINS, config.PROCESS_NAME)
    # 打开后商店可能不在前台，先置前再操作
    uia.activate_window(shop)
    log.info("药品商店已打开")
    return shop


def open_work_panel() -> object:
    """打开工作面板窗口，返回窗口控件。"""
    win = ensure_vpet()
    open_toolbar(win)
    _click_menu(config.UIA_MENU_INTERACT, ensure_front=True)  # 互动（顶层，点击前置前）
    _click_menu("工作")                                        # 工作（子菜单）
    panel = uia.find_window(config.WORK_PANEL_TITLE, config.PROCESS_NAME)
    # 面板可能不在前台，先置前再操作
    uia.activate_window(panel)
    log.info("工作面板已打开")
    return panel


def close_shop(shop=None) -> None:
    """关闭"更好买"商店窗口（优先图像识别关闭按钮，兜底 Alt+F4）。"""
    # 找图/点击前先置前商店窗口，避免被遮挡
    if shop is not None:
        uia.activate_window(shop)
    tpl = load_template(_nav_path("shop_close.png"))
    pos = find_on_screen(
        tpl, config.MATCH_THRESHOLD,
        scale_min=config.SCALE_MIN, scale_max=config.SCALE_MAX,
        scale_steps=config.SCALE_STEPS,
    )
    if pos is not None:
        from .screen import click

        x, y, _ = pos
        log.info("点击商店关闭按钮 @(%d, %d)", x, y)
        click(x, y)
    else:
        log.warning("未找到关闭按钮，尝试 Alt+F4")
        try:
            import pyautogui

            pyautogui.hotkey("alt", "f4")
        except Exception as e:  # noqa: BLE001
            log.warning("关闭商店失败: %s", e)
    wait(config.ACTION_DELAY)


# ---------------------------------------------------------------------------
# 商店翻页（图像识别导航图标）
# ---------------------------------------------------------------------------
def _pagination_region(shop):
    """返回商店翻页栏的屏幕搜索区域 (left, top, width, height)，shop 为 None 时返回 None。

    翻页栏固定在商店窗口底部一行（Pagination + 页码跳转 + 一次购买），高度约 40~50px。
    把匹配限制在窗口底部 50px 内，避免全屏搜索误命中侧边栏「升序/降序」箭头、
    商品卡片图标等相似图案（这些图案在多尺度缩放下会与翻页箭头产生假匹配）。
    """
    if shop is None:
        return None
    try:
        l, t, r, b = uia.get_rect(shop)
    except Exception:  # noqa: BLE001
        return None
    return (l, b - 50, r - l, 50)


def _next_page_available(shop=None) -> bool:
    """判断商店"下一页"是否可用。

    翻页按钮是 RepeatButton，其「启用/禁用」仅体现在箭头灰度差异（黑 vs 灰）。
    单一阈值会因交叉匹配（黑箭头模板也能匹配灰箭头按钮，约 0.87）而误判，
    这里同时匹配「启用(黑)」与「禁用(灰)」两个模板并比较置信度：启用更高则有下一页，
    禁用更高则已到末页。配合翻页栏区域搜索，排除相似图标的干扰。
    """
    if shop is not None:
        uia.activate_window(shop)
    region = _pagination_region(shop)
    kw = dict(scale_min=config.SCALE_MIN, scale_max=config.SCALE_MAX,
              scale_steps=config.SCALE_STEPS)
    # 低阈值仅用于确认「找到了翻页按钮」，真正的启用/禁用靠两模板置信度比较
    enabled = find_on_screen(load_template(_nav_path("next_enabled.png")), 0.6,
                             region=region, **kw)
    disabled = find_on_screen(load_template(_nav_path("next_disabled.png")), 0.6,
                              region=region, **kw)
    if enabled is None and disabled is None:
        return False  # 没找到翻页按钮
    if enabled is None:
        return False  # 只有禁用态 → 无下一页
    if disabled is None:
        return True  # 只有启用态 → 有下一页
    return enabled[2] > disabled[2]


def _click_next_page(shop=None) -> bool:
    """点击"下一页"，返回是否成功。"""
    if shop is not None:
        uia.activate_window(shop)
    region = _pagination_region(shop)
    tpl = load_template(_nav_path("next_enabled.png"))
    pos = find_on_screen(
        tpl, config.MATCH_THRESHOLD, region=region,
        scale_min=config.SCALE_MIN, scale_max=config.SCALE_MAX,
        scale_steps=config.SCALE_STEPS,
    )
    if pos is None:
        return False
    from .screen import click

    x, y, _ = pos
    log.info("点击下一页 @(%d, %d)", x, y)
    click(x, y)
    wait(config.PAGE_RENDER_DELAY)
    return True


def _nav_path(name: str) -> str:
    import os

    return os.path.join(config.NAV_DIR, name)


# ---------------------------------------------------------------------------
# 吃药 / 买药
# ---------------------------------------------------------------------------
def _click_shop_buttons(shop, button_name: str, label: str, retries: int = 3) -> int:
    """在商店当前页点击所有指定文案的按钮，返回点击数量（带渲染等待重试）。"""
    buttons = []
    for attempt in range(retries):
        buttons = uia.find_all_by_name(shop, "ButtonControl", button_name)
        if buttons:
            break
        log.debug("%s：未发现「%s」按钮，等待渲染 (%d/%d)",
                  label, button_name, attempt + 1, retries)
        wait(config.PAGE_RENDER_DELAY)
    log.info("%s：本页发现 %d 个「%s」按钮", label, len(buttons), button_name)
    for btn in buttons:
        try:
            uia.click_control(btn)
            wait(config.BUY_INTERVAL)
        except Exception as e:  # noqa: BLE001
            log.warning("点击「%s」按钮失败: %s", button_name, e)
    return len(buttons)


def _iterate_shop(button_name: str, label: str, max_pages: int = 5) -> int:
    """打开药品商店，逐页点击指定按钮，最后关闭商店，返回点击总数。"""
    shop = open_drug_shop()
    wait(config.PAGE_RENDER_DELAY)
    total = 0
    for _ in range(max_pages):
        total += _click_shop_buttons(shop, button_name, label)
        if not _next_page_available(shop):
            break
        _click_next_page(shop)
        wait(config.PAGE_RENDER_DELAY)
    close_shop(shop)
    log.info("%s完成，共点击 %d 次", label, total)
    return total


def take_medicine(max_pages: int = 5) -> int:
    """吃药：打开药品商店，逐页服用已有药品，返回服用次数。"""
    return _iterate_shop(config.SHOP_BTN_USE_DRUG, "吃药", max_pages)


def buy_drugs(max_pages: int = 5) -> int:
    """买药：打开药品商店，逐页购买 8 种药品，返回购买次数。"""
    return _iterate_shop(config.SHOP_BTN_BUY, "买药", max_pages)


def buy_drugs_by_vision() -> int:
    """
    买药（图像识别兜底方案）：按图库逐个查找 8 种药品，命中后在图标右下方点击"购买"。

    该方案不依赖 UIA 按钮定位，适合 UIA 受限时使用；点击坐标基于图标匹配位置 + 固定偏移。
    """
    shop = open_drug_shop()
    bought = 0
    for drug in config.DRUGS:
        pos = find_drug(
            _screenshot(), drug, config.DRUGS_DIR, config.MATCH_THRESHOLD,
            scale_min=config.SCALE_MIN, scale_max=config.SCALE_MAX,
            scale_steps=config.SCALE_STEPS,
        )
        if pos is None:
            log.info("未找到药品图标: %s（跳过）", drug)
            continue
        # 坐标点击前先置前商店窗口，避免点空
        uia.activate_window(shop)
        from .screen import click

        x, y, conf = pos
        bx, by = x + config.DRUG_BTN_OFFSET_X, y + config.DRUG_BTN_OFFSET_Y
        log.info("找到「%s」(置信 %.2f)，点击购买 @(%d, %d)", drug, conf, bx, by)
        click(bx, by)
        wait(config.BUY_INTERVAL)
        bought += 1
    log.info("图像识别买药完成，共购买 %d 件", bought)
    return bought


def _screenshot():
    from .screen import _screenshot_rgb

    return _screenshot_rgb()


# ---------------------------------------------------------------------------
# 文案工作
# ---------------------------------------------------------------------------
def start_work(work_name: str = None) -> None:
    """打开工作面板，选择指定工作并开始。"""
    work_name = work_name or config.WORK_NAME
    panel = open_work_panel()

    # 选择工作类型下拉框
    combo = uia.find_control(panel, "ComboBoxControl", automation_id=config.UIA_DETAIL_TYPES)
    log.info("展开工作类型下拉框")
    uia.click_control(combo)
    wait(config.ACTION_DELAY)

    # 在下拉列表中选择目标工作（下拉是 ComboBox 的 Popup 弹窗，跨窗口查找更稳）
    item = uia.find_control_anywhere(config.PROCESS_NAME, "ListItemControl", name=work_name)
    log.info("选择工作: %s", work_name)
    uia.click_control(item)
    wait(config.ACTION_DELAY)

    # 点击"开始工作"
    btn = uia.find_control(panel, "ButtonControl", automation_id=config.UIA_BTN_START)
    log.info("点击「开始工作」")
    uia.click_control(btn)
    wait(config.ACTION_DELAY)
    log.info("文案工作已开始")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def run_auto() -> None:
    """全自动流程：吃药 → 买药 → 开始文案工作 → 循环监控（可被 request_stop 中断）。"""
    reset_stop()
    ensure_vpet()
    log.info("=" * 50)
    log.info("VPet 桌宠自动脚本启动")

    take_medicine()
    buy_drugs()
    start_work()

    if not config.AUTO_LOOP:
        log.info("单次执行完成")
        return

    log.info("进入循环监控，间隔 %.0f 秒（点「停止」或 Ctrl+C 退出）", config.AUTO_CHECK_INTERVAL)
    while not STOP_EVENT.is_set():
        # 用 STOP_EVENT.wait 代替 time.sleep，停止信号可立即中断等待
        STOP_EVENT.wait(config.AUTO_CHECK_INTERVAL)
        if STOP_EVENT.is_set():
            break
        try:
            take_medicine()
        except KeyboardInterrupt:
            raise
        except Exception as e:  # noqa: BLE001
            log.error("循环内吃药异常（忽略并继续）: %s", e)
    log.info("自动流程已停止")
