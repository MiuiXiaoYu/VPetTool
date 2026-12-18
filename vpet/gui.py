# -*- coding: utf-8 -*-
"""
VPetTool 图形界面（Tkinter）。

可视化操作：吃药 / 买药 / 文案工作 / 一键自动 / 停止，
支持实时日志显示与主题换肤。业务逻辑复用 vpet.app，在后台线程执行，
避免阻塞界面主循环；日志与完成信号通过队列回传主线程，保证线程安全。
"""
import logging
import queue
import sys
import threading
import tkinter as tk
from tkinter import ttk

import config
from . import app as vpet_app
from .theme import DEFAULT_THEME, THEME_ORDER, THEMES, apply_theme

log = logging.getLogger("vpet.gui")

# 后台任务完成信号
_DONE = "__DONE__"


class _QueueHandler(logging.Handler):
    """把日志记录转发到队列，供 GUI 主线程轮询显示（线程安全桥接）。"""

    def __init__(self, q: queue.Queue):
        super().__init__()
        self._q = q

    def emit(self, record):
        try:
            self._q.put(("LOG", record.levelno, self.format(record)))
        except Exception:  # noqa: BLE001
            pass


class VPetToolApp:
    """主窗口应用。"""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.style = ttk.Style()
        self.theme_id = DEFAULT_THEME
        self.palette = apply_theme(self.style, self.theme_id)

        self.events: queue.Queue = queue.Queue()
        self.worker: threading.Thread = None
        self.running_label = ""

        self._setup_logging()
        self._build_ui()
        self._check_runtime()
        self._poll_events()

    # ------------------------------------------------------------------
    # 日志
    # ------------------------------------------------------------------
    def _setup_logging(self):
        logger = logging.getLogger("vpet")
        logger.setLevel(logging.INFO)
        # 移除旧的 QueueHandler，避免重复挂载
        for h in list(logger.handlers):
            if isinstance(h, _QueueHandler):
                logger.removeHandler(h)
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")
        handler = _QueueHandler(self.events)
        handler.setFormatter(fmt)
        logger.addHandler(handler)
        # 兜底：同时输出 stderr，保证无界面（或界面异常）时日志仍可见
        if not any(isinstance(h, logging.StreamHandler) for h in logger.handlers):
            sh = logging.StreamHandler(sys.stderr)
            sh.setFormatter(fmt)
            logger.addHandler(sh)

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _build_ui(self):
        self.root.title("VPetTool 桌宠自动化")
        self.root.geometry("780x620")
        self.root.minsize(620, 500)
        self.root.configure(bg=self.palette["canvas"])

        # 顶部：标题 + 主题选择
        header = ttk.Frame(self.root)
        header.pack(fill="x", padx=14, pady=(14, 4))
        ttk.Label(header, text="VPetTool 桌宠自动化", style="Title.TLabel").pack(side="left")

        ttk.Label(header, text="主题", style="Muted.TLabel").pack(side="right")
        theme_names = [THEMES[t]["name"] for t in THEME_ORDER]
        self.theme_var = tk.StringVar(value=THEMES[DEFAULT_THEME]["name"])
        combo = ttk.Combobox(
            header, textvariable=self.theme_var, values=theme_names, state="readonly", width=8
        )
        combo.pack(side="right", padx=(6, 0))
        combo.bind("<<ComboboxSelected>>", self._on_theme_change)

        # 操作区
        action = ttk.Frame(self.root, style="Panel.TFrame")
        action.pack(fill="x", padx=14, pady=6)
        ttk.Label(action, text="操作", style="Panel.TLabel").pack(anchor="w", padx=10, pady=(10, 2))
        btns = ttk.Frame(action, style="Panel.TFrame")
        btns.pack(anchor="w", padx=10, pady=(2, 10))
        self.btn_take = ttk.Button(btns, text="吃药", command=lambda: self._start(vpet_app.take_medicine, "吃药"))
        self.btn_buy = ttk.Button(btns, text="买药", command=lambda: self._start(vpet_app.buy_drugs, "买药"))
        self.btn_work = ttk.Button(btns, text="文案工作", command=lambda: self._start(self._do_work, "文案工作"))
        self.btn_auto = ttk.Button(
            btns, text="一键自动", style="Accent.TButton",
            command=lambda: self._start(vpet_app.run_auto, "一键自动"),
        )
        self.btn_stop = ttk.Button(btns, text="停止", style="Danger.TButton", command=self._stop, state="disabled")
        for b in (self.btn_take, self.btn_buy, self.btn_work, self.btn_auto, self.btn_stop):
            b.pack(side="left", padx=4)

        # 配置区
        cfg = ttk.Frame(self.root, style="Panel.TFrame")
        cfg.pack(fill="x", padx=14, pady=6)
        ttk.Label(cfg, text="配置", style="Panel.TLabel").pack(side="left", padx=10, pady=10)
        ttk.Label(cfg, text="工作名称", style="Panel.TLabel").pack(side="left", padx=(6, 4), pady=10)
        self.work_name = tk.StringVar(value=config.WORK_NAME)
        ttk.Entry(cfg, textvariable=self.work_name, width=16).pack(side="left", pady=10)
        ttk.Label(cfg, text="（VPet 创意工坊 MOD 里的工作名）", style="Muted.TLabel").pack(
            side="left", padx=6, pady=10
        )

        # 日志区
        logf = ttk.Frame(self.root, style="Panel.TFrame")
        logf.pack(fill="both", expand=True, padx=14, pady=(6, 4))
        ttk.Label(logf, text="运行日志", style="Panel.TLabel").pack(anchor="w", padx=10, pady=(8, 2))
        txtf = ttk.Frame(logf, style="Panel.TFrame")
        txtf.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.log_text = tk.Text(
            txtf, height=12, wrap="word", state="disabled",
            relief="flat", borderwidth=0, padx=8, pady=6,
        )
        scroll = ttk.Scrollbar(txtf, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self._apply_log_colors()

        # 状态栏
        self.status_var = tk.StringVar(value="就绪")
        ttk.Label(self.root, textvariable=self.status_var, style="Status.TLabel").pack(
            fill="x", padx=14, pady=(0, 10), anchor="w"
        )

    def _apply_log_colors(self):
        """按当前主题刷新日志区的背景/前景与级别 tag 颜色。"""
        p = self.palette
        self.log_text.configure(
            bg=p["log_bg"], fg=p["log_fg"],
            insertbackground=p["text"], selectbackground=p["accent_soft"],
        )
        for tag, color in (
            ("INFO", p["text"]),
            ("DEBUG", p["text_muted"]),
            ("WARNING", p["warning"]),
            ("ERROR", p["danger"]),
        ):
            self.log_text.tag_configure(tag, foreground=color)

    # ------------------------------------------------------------------
    # 动作
    # ------------------------------------------------------------------
    def _start(self, func, label):
        if self.worker is not None and self.worker.is_alive():
            return
        vpet_app.reset_stop()
        self._set_running(True, label)
        self._append_log("INFO", "—— 开始：%s ——" % label)
        self.worker = threading.Thread(target=self._worker_main, args=(func, label), daemon=True)
        self.worker.start()

    def _worker_main(self, func, label):
        try:
            func()
        except Exception as e:  # noqa: BLE001
            log.error("%s 执行失败: %s", label, e, exc_info=True)
        finally:
            self.events.put((_DONE, label))

    def _do_work(self):
        vpet_app.start_work(self.work_name.get().strip() or config.WORK_NAME)

    def _stop(self):
        vpet_app.request_stop()
        self._append_log("WARNING", "已请求停止，等待当前操作结束…")
        self.status_var.set("正在停止…")

    def _set_running(self, running: bool, label: str = ""):
        state = "disabled" if running else "normal"
        for b in (self.btn_take, self.btn_buy, self.btn_work, self.btn_auto):
            b.configure(state=state)
        self.btn_stop.configure(state="normal" if running else "disabled")
        self.status_var.set("运行中：%s" % label if running else "就绪")

    # ------------------------------------------------------------------
    # 运行环境检测
    # ------------------------------------------------------------------
    def _check_runtime(self):
        """启动时检测运行环境，不可用时在日志与状态栏提示（不阻止界面打开）。"""
        if sys.platform != "win32":
            self._append_log(
                "WARNING", "当前平台非 Windows，自动化功能不可用（需在 Windows 上运行 VPet）。"
            )
            self.status_var.set("提示：请在 Windows 上运行")
            return
        try:
            import uiautomation  # noqa: F401
            import pyautogui  # noqa: F401
            import numpy  # noqa: F401
            import PIL  # noqa: F401
        except ImportError as e:
            self._append_log(
                "ERROR", "缺少依赖 %s，请先执行 pip install -r requirements.txt" % getattr(e, "name", e)
            )
            self.status_var.set("提示：缺少依赖")
            return
        except RuntimeError as e:
            # numpy 2.x 与旧版 opencv 的 ABI 冲突会抛 RuntimeError。
            # config 已屏蔽 cv2 规避，这里是双保险：若仍触发，给出明确指引而非静默崩溃。
            self._append_log(
                "ERROR", "numpy 与 OpenCV 版本冲突，请执行：pip uninstall -y opencv-python opencv-python-headless"
            )
            self._append_log("ERROR", "详情：%s" % e)
            self.status_var.set("提示：依赖冲突")
            return

    # ------------------------------------------------------------------
    # 事件轮询（把队列里的日志/完成信号回传主线程）
    # ------------------------------------------------------------------
    def _poll_events(self):
        try:
            while True:
                item = self.events.get_nowait()
                if isinstance(item, tuple) and item[0] == _DONE:
                    self._on_done(item[1])
                elif isinstance(item, tuple) and item[0] == "LOG":
                    _, levelno, msg = item
                    self._append_log(logging.getLevelName(levelno), msg)
        except queue.Empty:
            pass
        self.root.after(100, self._poll_events)

    def _on_done(self, label):
        self._set_running(False)
        self._append_log("INFO", "—— 结束：%s ——" % label)
        self.status_var.set("就绪")

    def _append_log(self, tag, msg):
        if tag not in ("INFO", "DEBUG", "WARNING", "ERROR"):
            tag = "INFO"
        self.log_text.configure(state="normal")
        self.log_text.insert("end", msg + "\n", tag)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    # ------------------------------------------------------------------
    # 换肤
    # ------------------------------------------------------------------
    def _on_theme_change(self, _event=None):
        name = self.theme_var.get()
        for tid in THEME_ORDER:
            if THEMES[tid]["name"] == name:
                self.theme_id = tid
                break
        self.palette = apply_theme(self.style, self.theme_id)
        self.root.configure(bg=self.palette["canvas"])
        self._apply_log_colors()
        self._append_log("INFO", "已切换主题：%s" % name)


def launch():
    """启动 GUI 主循环。"""
    root = tk.Tk()
    VPetToolApp(root)
    root.mainloop()
