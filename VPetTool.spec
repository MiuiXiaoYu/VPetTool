# -*- mode: python ; coding: utf-8 -*-
"""
VPetTool PyInstaller 打包配置（Windows 单文件 EXE）。

打包命令：
    pyinstaller VPetTool.spec --noconfirm --clean

产物：dist/VPetTool.exe
说明：单文件（onefile）模式，运行时资源解压到 sys._MEIPASS，
      config.py 已按 sys.frozen 兼容该路径，源码运行与打包后行为一致。
"""
import os

from PyInstaller.utils.hooks import collect_all

# spec 所在目录即项目根目录。SPECPATH 是 PyInstaller 注入的「spec 文件所在目录」的
# 绝对路径，本身就是目录，直接用即可（切勿再套一层 dirname，会少一级目录）。
ROOT = os.path.abspath(SPECPATH)

# 图像资源（药品图标 + 商店导航图标）
datas = [
    (os.path.join(ROOT, "resources", "drugs"), "resources/drugs"),
    (os.path.join(ROOT, "resources", "navigation"), "resources/navigation"),
]
binaries = []
hiddenimports = []

# 收集第三方包的完整 data / binary / hidden imports，避免打包后运行缺模块。
# 重点：numpy（FFT + 数组运算）、PIL（图像读取，插件动态导入）、
# pyautogui（依赖 pyscreeze 等子包）、uiautomation（ctypes 动态加载）。
for pkg in ("numpy", "PIL", "pyautogui", "uiautomation", "psutil"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

a = Analysis(
    ["main.py"],
    pathex=[ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="VPetTool",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,   # GitHub runner 未预装 upx，避免告警；本地可自行改为 True
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,   # 保留控制台：CLI 模式（auto/...）日志 + GUI 模式辅助日志均可见
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
