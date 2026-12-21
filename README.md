# VPetTool

VPet 桌宠自动化脚本。把原「影刀（RPA）」版「桌宠文案」程序，改写成**无需影刀运行时、可直接执行的 Python 脚本**，实现桌宠的自动化「吃药 / 买药 / 挂机文案工作」。

> 目标程序：[LorisYounger/VPet](https://github.com/LorisYounger/VPet) —— 开源虚拟桌宠模拟器（WPF/C#，桌面端进程 `VPet-Simulator.Windows`）。

---

## 功能

| 命令 | 对应原影刀流程 | 说明 |
| --- | --- | --- |
| `auto` | `main` 主流程 | 吃药 → 买药 → 开始文案工作 → 循环监控 |
| `take-medicine` | `吃药初始化` | 打开商店药品分类，服用已有药品（治疗生病） |
| `buy-drugs` | `买药` | 打开商店药品分类，逐页购买 8 种药品 |
| `work` | `文案` / `文案主流程` | 打开工作面板，选择「文案」并开始工作 |
| `selftest` | — | 自检诊断（环境/资源/图像/进程/窗口/菜单，逐环定位故障） |

8 种药品：维生素C含片、速效救心丸、健胃整肠丸、钙片、大力丸、布洛芬缓释胶囊、阿司匹林、666感冒灵颗粒。

---

## 环境要求

- **Windows**（依赖 UI Automation，不支持 macOS / Linux 直接运行）
- **Python 3.9+**
- 已安装并启动 [VPet 桌宠](https://github.com/LorisYounger/VPet)（Steam 版或源码版均可）

---

## 安装

```bat
:: 1. 克隆 / 下载本项目
:: 2. 进入项目目录，安装依赖
pip install -r requirements.txt
```

> 依赖已锁定 `numpy<2.0`。若你本机曾装过 numpy 2.x，请重跑上面的安装命令（会自动降级到 1.x）。
> 即便不降级，程序启动时也会**自动屏蔽 `cv2`（OpenCV）**，规避 numpy 2.x 与旧版 opencv 的 C-ABI 冲突
> （报错 `module compiled against ABI version 0x1000009 ...`），因此 numpy 2.x 环境也能正常运行。
> 若仍遇到该报错，请手动执行 `pip uninstall -y opencv-python opencv-python-headless` 后重启。

依赖：`uiautomation`（UI 控件定位）、`pyautogui`（截屏 + 鼠标模拟）、`numpy` + `Pillow`（图像匹配）、`psutil`（进程查找）。
图形界面使用 Python 标准库 `tkinter`（无需额外安装）。

---

## 使用

**方式一（推荐）：图形界面**

```bat
python main.py            :: 或 python main.py gui
```

打开可视化窗口，点击「吃药 / 买药 / 文案工作 / 一键自动」按钮即可操作，实时日志与运行状态在窗口内展示；右上角可切换主题（默认「青竹」）。

**方式二：命令行**

```bat
python main.py auto              :: 全自动
python main.py take-medicine     :: 仅吃药
python main.py buy-drugs         :: 仅买药
python main.py work              :: 仅开始文案工作
python main.py work --name 文案  :: 指定工作名称
python main.py selftest          :: 自检诊断（只读，不点击）
python main.py selftest --toolbar  :: + 右键唤出工具栏测试
python main.py selftest --full     :: + 完整吃药链路测试
```

**方式三：双击 `run.bat`**，按菜单选择功能。

> 运行前请先启动 VPet 桌宠，并把桌宠放到屏幕上一块不被遮挡的区域。

---

## 工作原理

与影刀原版一致，采用**两条腿走路**：

1. **UI Automation（UIA）**：按 `AutomationId` / 控件名定位 VPet 的 WPF 控件
   （主窗口、`投喂→药品` 菜单、`detailTypes` 下拉框、`btnStart` 按钮、商店「购买/服用」按钮等），
   定位后转为**真实鼠标点击**（WPF 菜单展开依赖鼠标事件，直接 Invoke 不可靠）。
2. **图像识别**：用 numpy FFT 归一化互相关（NCC）+ Pillow 读图实现模板匹配（多尺度、透明通道掩码），
   识别商店翻页导航（上一页/下一页可用性），并作为 UIA 失效时的兜底（`buy_drugs_by_vision`）。
   不依赖 OpenCV，体积更小。

所有可调参数集中在 [`config.py`](config.py)，注释标明含义与出处。

---

## 配置（按需修改 `config.py`）

| 配置项 | 说明 | 默认值 |
| --- | --- | --- |
| `PROCESS_NAME` | VPet 进程名 | `VPet-Simulator.Windows` |
| `WORK_NAME` | 文案工作名称（依赖 MOD） | `文案` |
| `MATCH_THRESHOLD` | 图像匹配阈值 | `0.85` |
| `DRUG_BTN_OFFSET_X/Y` | 图标→按钮偏移（兜底方案） | `127 / 41` |
| `AUTO_CHECK_INTERVAL` | 自动循环检查间隔（秒） | `300` |
| `AUTO_LOOP` | 是否循环 | `True` |

---

## 目录结构

```
VPetTool/
├── main.py               # 入口（默认 GUI，也可走 CLI 子命令）
├── config.py             # 全局配置（单一事实来源）
├── run.bat               # Windows 一键启动
├── requirements.txt
├── vpet/
│   ├── app.py            # 业务操作（吃药/买药/工作/主流程）
│   ├── gui.py            # 图形界面（Tkinter）
│   ├── theme.py          # 主题系统（默认青竹，15 套换肤）
│   ├── uia_client.py     # UIA 定位与点击封装
│   ├── vision.py         # 图像识别（平台无关）
│   ├── screen.py         # 截屏 + 鼠标模拟
│   └── selftest.py       # 自检诊断（环境/资源/图像/进程/窗口/菜单）
├── resources/
│   ├── drugs/            # 8 种药品图标（源自影刀图库）
│   └── navigation/       # 商店翻页导航图标
└── tests/
    ├── test_vision.py    # 图像识别单元测试（平台无关）
    └── test_uia_client.py # UIA 封装单元测试（mock 回归）
```

---

## 测试

图像识别与 UIA 封装模块的平台无关部分，可在任意系统验证：

```bash
python -m unittest discover -s tests -v
```

在 **Windows 实机**上做端到端诊断（逐步定位是哪一环出问题）：

```bat
python main.py selftest          :: 只读自检（环境/资源/图像/进程/窗口/菜单）
python main.py selftest --toolbar :: + 右键唤出工具栏
python main.py selftest --full    :: + 完整吃药链路
```

---

## 已知限制

1. **影刀流程本身是加密的**（`.pybx` 与 `.dev/*.flow.json` 均为加密/编译产物，无法解出原版可视化流程的
   分支、循环次数、文本等细节）。本脚本依据其**明文资产**（`selectorsV2.xml` 元素库、`imagesV2.xml` 图库、
   `package.json` 流程结构）与 VPet 源码**重建功能等价逻辑**，操作顺序与判空/重试策略为合理推断。
2. **「文案」为创意工坊 MOD 自定义工作**，非 VPet 原版内置；工作名称需与你的 MOD 一致（默认 `文案`，
   否则改 `config.WORK_NAME`）。
3. **图像识别与坐标点击对分辨率/主题敏感**。`DRUG_BTN_OFFSET_X/Y` 来自 1080p 实测，其他分辨率需按比例调整；
   首选 UIA 按钮定位可规避此问题。
4. **本机（Linux 沙箱）无法实跑** Windows UIA 与真实 VPet，故 UIA 交互链路仅通过静态审查 + VPet 源码对照验证，
   未做真机回归。首次在 Windows 上运行时，建议先单独跑 `buy-drugs` / `work` 观察日志逐项确认。
5. **购买/服用数量**默认每次 1 件（对应商店「一次购买 = 1」）；如需批量请自行在脚本内扩展。

---

## 免责声明

本项目仅用于个人学习与自动化**自己账号**的 VPet 桌宠，请遵守 VPet 的
[Apache License 2.0](https://github.com/LorisYounger/VPet/blob/main/LICENSE) 与相关服务条款。
因使用本脚本产生的任何后果（含账号风险）由使用者自行承担。
