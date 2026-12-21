# -*- coding: utf-8 -*-
"""
VPetTool 自检诊断脚本（Windows 实机诊断用）。

用途：一次性跑完「环境 → 资源 → 图像识别 → 进程 → 窗口 → 菜单」整条链路，
逐步定位 VPet 自动化哪一环出了问题，避免反复跑完整流程再报错。

分层（副作用递增）：
  - 默认（只读，不点击、不激活）：环境、资源、图像识别（合成图）、进程、窗口、菜单项
  - --toolbar：额外右键唤出工具栏并检测「投喂」是否出现（会把 VPet 置前并右键桌宠）
  - --full  ：额外跑完整「吃药」链路（会打开并关闭药品商店）

退出码：0=无失败项；1=存在失败项（WARN/SKIP 不算失败）。

运行方式：
    python main.py selftest               # 只读自检
    python main.py selftest --toolbar     # + 工具栏唤出测试
    python main.py selftest --full        # + 完整吃药链路
"""
import os
import sys

# 保证无论从哪个目录运行都能 import config 与 vpet 包。
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJ_DIR = os.path.dirname(_THIS_DIR)
if _PROJ_DIR not in sys.path:
    sys.path.insert(0, _PROJ_DIR)

# 必须最先 import config：触发 cv2 屏蔽，规避 numpy 2.x + 旧版 opencv 的 C-ABI 冲突。
import config  # noqa: E402

IS_WINDOWS = sys.platform == "win32"

_MARK = {
    "PASS": "[PASS]",
    "FAIL": "[FAIL]",
    "WARN": "[WARN]",
    "SKIP": "[SKIP]",
    "INFO": "[INFO]",
}


class Reporter:
    """收集并打印每条检查结果，最后汇总。"""

    def __init__(self):
        self.rows = []

    def add(self, name, status, *detail):
        self.rows.append((name, status, detail))
        mark = _MARK.get(status, "[??]")
        line = "%s %s" % (mark, name)
        for d in detail:
            line += "  " + str(d)
        print(line)

    def summary(self):
        counts = {}
        for _, s, _ in self.rows:
            counts[s] = counts.get(s, 0) + 1
        print()
        print("=" * 60)
        print("自检结果汇总：")
        for s in ("PASS", "WARN", "SKIP", "FAIL"):
            if counts.get(s):
                print("  %-4s %d 项" % (s, counts[s]))
        fails = counts.get("FAIL", 0)
        print("  共 %d 项，失败 %d 项" % (len(self.rows), fails))
        print("=" * 60)
        return fails


def _module_version(name):
    try:
        mod = __import__(name)
        return getattr(mod, "__version__", getattr(mod, "VERSION", "?"))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 1. 环境自检
# ---------------------------------------------------------------------------
def check_env(rep):
    rep.add("平台", "PASS" if IS_WINDOWS else "WARN",
            "sys.platform=%s" % sys.platform,
            "" if IS_WINDOWS else "UIA/进程/窗口/菜单测试将在本平台跳过")

    # numpy 版本（cv2 已由 config 屏蔽，numpy 2.x 本身可用）
    ver = _module_version("numpy")
    rep.add("numpy", "PASS" if ver else "FAIL", "版本 %s" % ver)

    # cv2 屏蔽是否生效
    if sys.modules.get("cv2") is None:
        rep.add("cv2 屏蔽", "PASS", "sys.modules['cv2']=None，import cv2 将抛 ImportError（被 pyscreeze 干净接住）")
    else:
        rep.add("cv2 屏蔽", "FAIL", "config.py 未屏蔽 cv2，存在 numpy2.x+旧opencv ABI 冲突风险")

    # 通用依赖（pyautogui 的 import 会连带验证 cv2 屏蔽是否真的规避了 ABI 冲突）
    for mod in ("PIL", "psutil", "pyautogui"):
        try:
            __import__(mod)
            rep.add("依赖 %s" % mod, "PASS", "版本 %s" % _module_version(mod))
        except ImportError as e:
            rep.add("依赖 %s" % mod, "FAIL", "缺少 %s，请执行 pip install -r requirements.txt" % getattr(e, "name", e))
        except RuntimeError as e:
            rep.add("依赖 %s" % mod, "FAIL", "RuntimeError: %s（疑似 numpy 与 opencv 的 C-ABI 冲突）" % e)
        except Exception as e:  # noqa: BLE001
            # 其他异常：如 Linux 无显示环境时 pyautogui 导入阶段连 X11 失败。
            if IS_WINDOWS:
                rep.add("依赖 %s" % mod, "FAIL", "%s: %s" % (type(e).__name__, e))
            else:
                rep.add("依赖 %s" % mod, "WARN", "本平台无法验证导入: %s" % e)

    # Windows 专属依赖：uiautomation/comtypes 依赖 COM，非 Windows 上导入必然失败（属预期）。
    for mod in ("uiautomation", "comtypes"):
        try:
            __import__(mod)
            rep.add("依赖 %s" % mod, "PASS", "版本 %s" % _module_version(mod))
        except ImportError as e:
            if IS_WINDOWS:
                rep.add("依赖 %s" % mod, "FAIL", "缺少 %s，请执行 pip install -r requirements.txt" % getattr(e, "name", e))
            else:
                rep.add("依赖 %s" % mod, "WARN", "Windows 专属（依赖 COM），本平台无法验证")
        except Exception as e:  # noqa: BLE001
            rep.add("依赖 %s" % mod, "FAIL" if IS_WINDOWS else "WARN",
                    "%s: %s" % (type(e).__name__, e))


# ---------------------------------------------------------------------------
# 2. 图像资源完整性
# ---------------------------------------------------------------------------
def check_resources(rep):
    missing = [n for n in config.DRUGS
               if not os.path.exists(os.path.join(config.DRUGS_DIR, n + ".png"))]
    if missing:
        rep.add("药品模板", "FAIL", "缺少 %d 个: %s" % (len(missing), missing))
    else:
        rep.add("药品模板", "PASS", "%d 个全部存在" % len(config.DRUGS))

    nav = sorted(f for f in os.listdir(config.NAV_DIR) if f.endswith(".png"))
    rep.add("导航/关闭模板", "PASS" if nav else "FAIL", "%d 个: %s" % (len(nav), nav))

    # 逐一加载验证可读 + 尺寸合理（模板损坏/空文件能提前暴露）
    from vpet.vision import load_template
    bad = []
    for f in nav:
        try:
            tpl = load_template(os.path.join(config.NAV_DIR, f))
            if tpl.w <= 0 or tpl.h <= 0:
                bad.append(f)
        except Exception as e:  # noqa: BLE001
            bad.append("%s(%s)" % (f, e))
    rep.add("模板可加载", "PASS" if not bad else "FAIL", "损坏: %s" % (bad or "无"))


# ---------------------------------------------------------------------------
# 3. 图像识别自检（合成图，平台无关）
# ---------------------------------------------------------------------------
def _embed_gray(screen_rgb, gray, cx, cy):
    """把灰度块 gray 嵌入 RGB 图中心 (cx, cy)，返回新 RGB 图（用于合成测试图）。"""
    import numpy as np
    h, w = gray.shape
    g = (screen_rgb[..., 0] * 0.299 + screen_rgb[..., 1] * 0.587
         + screen_rgb[..., 2] * 0.114).astype(np.float32)
    x0, y0 = cx - w // 2, cy - h // 2
    g[y0:y0 + h, x0:x0 + w] = gray
    return np.stack([g, g, g], -1).astype(np.uint8)


def check_vision(rep):
    import numpy as np
    from vpet.vision import load_template, match_template
    try:
        tpl = load_template(os.path.join(config.DRUGS_DIR, config.DRUGS[0] + ".png"))
        cx, cy = 300, 200
        screen = _embed_gray(np.full((400, 600, 3), 240, dtype=np.uint8), tpl.gray, cx, cy)
        res = match_template(screen, tpl, config.MATCH_THRESHOLD,
                             scale_min=1.0, scale_max=1.0, scale_steps=1)
        if res is None:
            rep.add("图像识别（嵌入命中）", "FAIL", "未匹配到嵌入的药品模板")
        else:
            x, y, conf = res
            ok = abs(x - cx) <= 5 and abs(y - cy) <= 5
            rep.add("图像识别（嵌入命中）", "PASS" if ok else "FAIL",
                    "命中@(%d,%d) 期望@(%d,%d) 置信度=%.3f" % (x, y, cx, cy, conf))

        # 平坦区域（纯色屏）不得产生假高置信度（NCC 0/0 数值爆炸回归）
        flat = np.full((400, 600, 3), 240, dtype=np.uint8)
        r2 = match_template(flat, tpl, 0.0, scale_min=1.0, scale_max=1.0, scale_steps=1)
        if r2 is not None and r2[2] > 1.0:
            rep.add("图像识别（平坦区防护）", "FAIL", "纯色屏置信度=%.3f 爆表（应 <=1.0）" % r2[2])
        else:
            rep.add("图像识别（平坦区防护）", "PASS", "纯色屏置信度在 [-1,1] 内")
    except Exception as e:  # noqa: BLE001
        rep.add("图像识别自检", "FAIL", str(e))


# ---------------------------------------------------------------------------
# 4. 进程 / 窗口 / 菜单（Windows + VPet 运行才可测）
# ---------------------------------------------------------------------------
def _vpet_pids():
    from vpet import uia_client as uia
    return uia.get_process_pids(config.PROCESS_NAME)


def check_process(rep):
    if not IS_WINDOWS:
        rep.add("VPet 进程", "SKIP", "非 Windows 平台")
        return
    pids = _vpet_pids()
    if pids:
        rep.add("VPet 进程", "PASS", "PID=%s" % pids)
    else:
        rep.add("VPet 进程", "FAIL", "未找到 %s.exe，请先启动 VPet" % config.PROCESS_NAME)


def check_window(rep):
    if not IS_WINDOWS:
        rep.add("主窗口", "SKIP", "非 Windows 平台")
        return
    if not _vpet_pids():
        rep.add("主窗口", "SKIP", "VPet 未运行，跳过")
        return
    from vpet import uia_client as uia
    try:
        win = uia.find_main_window(config.PROCESS_NAME, config.MAIN_WINDOW_TITLE)
        l, t, r, b = uia.get_rect(win)
        rep.add("主窗口", "PASS", "标题=%s 矩形=(%d,%d,%d,%d) 尺寸=%dx%d"
                % (config.MAIN_WINDOW_TITLE, l, t, r, b, r - l, b - t))
    except Exception as e:  # noqa: BLE001
        rep.add("主窗口", "FAIL", str(e))


def _menu_contains(items, name):
    """判断 name 是否出现在菜单项列表里（去掉 UIA:/MSAA: 前缀后精确比较）。"""
    return any(name == it.split(":", 1)[-1] for it in items)


def check_menu(rep):
    if not IS_WINDOWS:
        rep.add("菜单项检测", "SKIP", "非 Windows 平台")
        return
    if not _vpet_pids():
        rep.add("菜单项检测", "SKIP", "VPet 未运行，跳过")
        return
    from vpet import uia_client as uia
    items = uia.list_menu_items(config.PROCESS_NAME)
    rep.add("菜单项列表", "INFO", items if items else "（无）")

    # 工具栏默认隐藏时，「投喂/互动」检测不到属正常；子菜单「药品/工作」未展开也检测不到。
    # 因此这里用 WARN（而非 FAIL）提示，配合 --toolbar 做真正的唤出测试。
    for name in (config.UIA_MENU_FEED, config.UIA_MENU_INTERACT, config.UIA_MENU_DRUG, "工作"):
        rep.add("菜单项「%s」" % name, "PASS" if _menu_contains(items, name) else "WARN",
                "已检测到" if _menu_contains(items, name) else "未检测到（工具栏/子菜单可能未展开）")

    # 若一个菜单项都没有，导出控件树概要帮助定位菜单暴露方式
    if not items:
        tree = uia.dump_tree(config.PROCESS_NAME)
        rep.add("控件树概要", "INFO", "共 %d 项，前 60 项: %s" % (len(tree), tree[:60]))


# ---------------------------------------------------------------------------
# 5. 工具栏唤出（交互，需 --toolbar）
# ---------------------------------------------------------------------------
def check_toolbar(rep):
    if not IS_WINDOWS:
        rep.add("工具栏唤出", "SKIP", "非 Windows 平台")
        return
    if not _vpet_pids():
        rep.add("工具栏唤出", "SKIP", "VPet 未运行，跳过")
        return
    from vpet import app
    from vpet.screen import save_screenshot
    try:
        app.open_toolbar()
        rep.add("工具栏唤出", "PASS", "已检测到「%s」菜单" % config.UIA_MENU_FEED)
    except Exception as e:  # noqa: BLE001
        rep.add("工具栏唤出", "FAIL", str(e))
        shot = os.path.join(os.getcwd(), "VPetTool_selftest_debug.png")
        if save_screenshot(shot):
            rep.add("失败现场截图", "INFO", shot)


# ---------------------------------------------------------------------------
# 6. 完整吃药链路（交互，需 --full）
# ---------------------------------------------------------------------------
def check_full(rep):
    if not IS_WINDOWS:
        rep.add("完整吃药链路", "SKIP", "非 Windows 平台")
        return
    if not _vpet_pids():
        rep.add("完整吃药链路", "SKIP", "VPet 未运行，跳过")
        return
    from vpet import app
    try:
        n = app.take_medicine()
        rep.add("完整吃药链路", "PASS", "点击「%s」%d 次" % (config.SHOP_BTN_USE_DRUG, n))
    except Exception as e:  # noqa: BLE001
        rep.add("完整吃药链路", "FAIL", str(e))


def run(toolbar=False, full=False) -> int:
    """执行自检，返回失败项数（0 表示全部通过）。"""
    rep = Reporter()
    print("VPetTool 自检诊断")
    print("平台: %s | 进程名: %s | 主窗口标题: %s"
          % (sys.platform, config.PROCESS_NAME, config.MAIN_WINDOW_TITLE))
    print("-" * 60)

    check_env(rep)
    check_resources(rep)
    check_vision(rep)
    check_process(rep)
    check_window(rep)
    check_menu(rep)
    if toolbar or full:
        check_toolbar(rep)
    if full:
        check_full(rep)

    return rep.summary()
