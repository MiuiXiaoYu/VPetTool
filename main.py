# -*- coding: utf-8 -*-
"""
VPetTool 命令行入口。

用法示例（Windows）：
    python main.py auto              # 全自动：吃药 + 买药 + 文案工作 + 循环
    python main.py take-medicine     # 仅吃药
    python main.py buy-drugs         # 仅买药
    python main.py work              # 仅开始文案工作
    python main.py work --name 文案  # 指定工作名称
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
    _check_env()

    import config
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
