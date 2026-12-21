# -*- coding: utf-8 -*-
"""
VPetTool 命令行入口。

用法示例（Windows）：
    python main.py auto              # 全自动：吃药 + 买药 + 文案工作 + 循环
    python main.py take-medicine     # 仅吃药
    python main.py buy-drugs         # 仅买药
    python main.py work              # 仅开始文案工作
    python main.py work --name 文案  # 指定工作名称
    python main.py selftest          # 自检诊断（只读：环境/资源/图像/进程/窗口/菜单）
    python main.py selftest --toolbar  # + 右键唤出工具栏测试
    python main.py selftest --full     # + 完整吃药链路测试
"""
import argparse
import logging
import sys


def _setup_logging(verbose: bool):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def _print_abi_hint(err):
    """打印 numpy 与旧版 OpenCV 的 C-ABI 冲突解决提示。"""
    print("错误：检测到 numpy 与已安装的 OpenCV 版本不兼容（C-ABI 冲突）。", file=sys.stderr)
    print("  报错信息: %s" % err, file=sys.stderr)
    print("  解决办法（任选其一）：", file=sys.stderr)
    print("  1. 卸载旧版 OpenCV: pip uninstall -y opencv-python opencv-python-headless", file=sys.stderr)
    print('  2. 将 numpy 降到 1.x: pip install "numpy<2"', file=sys.stderr)
    print("  处理完后重新运行本程序。", file=sys.stderr)


def _check_env():
    """检查运行环境（Windows + 依赖），给出友好报错。"""
    if sys.platform != "win32":
        print("错误：本脚本依赖 Windows UI Automation，必须在 Windows 上运行。", file=sys.stderr)
        print("当前平台: " + sys.platform, file=sys.stderr)
        sys.exit(1)
    try:
        import uiautomation  # noqa: F401
        import pyautogui  # noqa: F401
        import numpy  # noqa: F401
        import PIL  # noqa: F401
    except ImportError as e:
        print(f"错误：缺少依赖 {e.name}。请先执行: pip install -r requirements.txt",
              file=sys.stderr)
        sys.exit(1)
    except RuntimeError as e:
        # numpy 2.x 与旧版 opencv 的 ABI 冲突会抛 RuntimeError。
        # 正常情况下 config.py 已屏蔽 cv2 规避此问题，这里作为双保险兜底提示。
        _print_abi_hint(e)
        sys.exit(1)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="VPetTool",
        description="VPet 桌宠自动化脚本（吃药 / 买药 / 文案工作）",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("gui", help="启动图形界面（默认）")
    sub.add_parser("auto", help="全自动流程（吃药+买药+文案工作+循环监控）")
    sub.add_parser("take-medicine", help="仅吃药（服用已有药品）")
    sub.add_parser("buy-drugs", help="仅买药（购买 8 种药品）")

    p_work = sub.add_parser("work", help="仅开始文案工作")
    p_work.add_argument("--name", default=None, help="工作名称（默认取 config.WORK_NAME）")

    p_selftest = sub.add_parser("selftest", help="自检诊断（环境/资源/图像/进程/窗口/菜单）")
    p_selftest.add_argument("--toolbar", action="store_true",
                            help="额外测试右键唤出工具栏（会把 VPet 置前并右键桌宠）")
    p_selftest.add_argument("--full", action="store_true",
                            help="额外跑完整吃药链路（会打开并关闭药品商店）")

    parser.add_argument("-v", "--verbose", action="store_true", help="输出调试日志")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)

    # 默认（无子命令）或显式 gui → 启动图形界面（日志由 gui 内部管理）
    if args.command in (None, "gui"):
        from vpet.gui import launch

        launch()
        return

    _setup_logging(args.verbose)
    import config  # 先 import config：触发 cv2 屏蔽，避免 numpy 2.x + 旧 opencv 的 ABI 冲突

    # selftest 独立于 Windows 环境检查：只读部分（环境/资源/图像识别）可在非 Windows 平台运行，
    # UIA 相关部分在脚本内部按平台自动跳过。
    if args.command == "selftest":
        from vpet.selftest import run

        sys.exit(run(toolbar=args.toolbar, full=args.full))

    _check_env()

    from vpet import app

    if args.command == "auto":
        app.run_auto()
    elif args.command == "take-medicine":
        app.take_medicine()
    elif args.command == "buy-drugs":
        app.buy_drugs()
    elif args.command == "work":
        app.start_work(args.name or config.WORK_NAME)
    else:
        build_parser().print_help()
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已手动中断。")
        sys.exit(130)
    except Exception as e:  # noqa: BLE001
        logging.getLogger("vpet").error("执行失败: %s", e, exc_info=True)
        sys.exit(1)
