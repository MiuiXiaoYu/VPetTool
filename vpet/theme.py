# -*- coding: utf-8 -*-
"""
VPetTool 主题系统（Token 单一事实源）。

配色 token 遵循皮肤设计规范的默认「青竹」主题，内置 15 套主题。
界面只引用本文件里的 token，不散落魔法值；换肤通过 apply_theme 切换。
"""

# 主题展示顺序（默认青竹排第一）
THEME_ORDER = [
    "bamboo",
    "deepspace",
    "graphite",
    "dawn",
    "azure",
    "twilight",
    "inkjade",
    "amber",
    "cinnabar",
    "frost",
    "neon",
    "dragon",
    "cloud",
    "meander",
    "drift"
]


THEMES = {
    'bamboo': {
        "name": '青竹',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#EFF3EB",
                        "surface": "#F9FBF6",
                        "raised": "#FFFFFF",
                        "subtle": "#E2EADD",
                        "inset": "#E9EFE5"
                },
                "border": {
                        "subtle": "#DCE5D6",
                        "default": "#B9CCB4",
                        "strong": "#8AA785"
                },
                "fg": {
                        "primary": "#18251C",
                        "secondary": "#42543F",
                        "muted": "#74856F",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#2F5A3D",
                        "hover": "#254A32",
                        "active": "#1B3A26",
                        "soft": "#D8E6D4"
                },
                "status": {
                        "success": "#3B7A4C",
                        "warning": "#8A6412",
                        "danger": "#A83B33",
                        "info": "#2C6A8C"
                }
        },
    },
    'deepspace': {
        "name": '深空',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#1E2227",
                        "surface": "#25292E",
                        "raised": "#2C3138",
                        "subtle": "#333941",
                        "inset": "#1A1E22"
                },
                "border": {
                        "subtle": "#2F353C",
                        "default": "#3D444D",
                        "strong": "#545C66"
                },
                "fg": {
                        "primary": "#E4E7EA",
                        "secondary": "#AAB2BC",
                        "muted": "#7A828C",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#4E9CF0",
                        "hover": "#6FAEF3",
                        "active": "#1F82EC",
                        "soft": "#203346"
                },
                "status": {
                        "success": "#5DBE7C",
                        "warning": "#D8A63C",
                        "danger": "#E06C5B",
                        "info": "#5AB0D8"
                }
        },
    },
    'graphite': {
        "name": '石墨',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#2B2D30",
                        "surface": "#313335",
                        "raised": "#3C3F41",
                        "subtle": "#45494C",
                        "inset": "#25282A"
                },
                "border": {
                        "subtle": "#3E4145",
                        "default": "#4E5254",
                        "strong": "#6C7073"
                },
                "fg": {
                        "primary": "#DFE1E5",
                        "secondary": "#ADB0B5",
                        "muted": "#808287",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#6394F8",
                        "hover": "#85ABFA",
                        "active": "#3273F6",
                        "soft": "#223047"
                },
                "status": {
                        "success": "#6AAB65",
                        "warning": "#CD8C5D",
                        "danger": "#E77C85",
                        "info": "#58A5C8"
                }
        },
    },
    'dawn': {
        "name": '晨曦',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#FDF8F4",
                        "surface": "#FFFFFF",
                        "raised": "#FFFFFF",
                        "subtle": "#F7EDE4",
                        "inset": "#FBF3EC"
                },
                "border": {
                        "subtle": "#EFE1D6",
                        "default": "#DFCCBC",
                        "strong": "#BFA894"
                },
                "fg": {
                        "primary": "#2B211A",
                        "secondary": "#5C4A3D",
                        "muted": "#93806F",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#AE492B",
                        "hover": "#953F25",
                        "active": "#7D341F",
                        "soft": "#F8E4DA"
                },
                "status": {
                        "success": "#49814E",
                        "warning": "#966C1F",
                        "danger": "#C0392B",
                        "info": "#3D7E9B"
                }
        },
    },
    'azure': {
        "name": '海蓝',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#F2F6FC",
                        "surface": "#FFFFFF",
                        "raised": "#FFFFFF",
                        "subtle": "#E6EFFB",
                        "inset": "#EDF3FC"
                },
                "border": {
                        "subtle": "#DEE8F6",
                        "default": "#C2D4EC",
                        "strong": "#9AB6DE"
                },
                "fg": {
                        "primary": "#17212F",
                        "secondary": "#45566E",
                        "muted": "#74879F",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#2563C9",
                        "hover": "#2056AF",
                        "active": "#1B4A95",
                        "soft": "#DEE9FA"
                },
                "status": {
                        "success": "#2B8365",
                        "warning": "#9D691A",
                        "danger": "#C63A3A",
                        "info": "#2F72B5"
                }
        },
    },
    'twilight': {
        "name": '暮紫',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#211E2B",
                        "surface": "#282433",
                        "raised": "#302B3E",
                        "subtle": "#3A3450",
                        "inset": "#1B1925"
                },
                "border": {
                        "subtle": "#373248",
                        "default": "#474162",
                        "strong": "#5E5680"
                },
                "fg": {
                        "primary": "#EDEAF5",
                        "secondary": "#B6AFCC",
                        "muted": "#827A99",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#A48EED",
                        "hover": "#BDADF2",
                        "active": "#8162E6",
                        "soft": "#362E52"
                },
                "status": {
                        "success": "#4FB07A",
                        "warning": "#D19A3C",
                        "danger": "#E26373",
                        "info": "#5D95DA"
                }
        },
    },
    'inkjade': {
        "name": '墨玉',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#1C1F1D",
                        "surface": "#222624",
                        "raised": "#282D2A",
                        "subtle": "#2F3532",
                        "inset": "#171A18"
                },
                "border": {
                        "subtle": "#2C312E",
                        "default": "#3A413D",
                        "strong": "#515A55"
                },
                "fg": {
                        "primary": "#E8EBE9",
                        "secondary": "#A9B1AD",
                        "muted": "#79817D",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#7FC7A4",
                        "hover": "#98D2B6",
                        "active": "#5CB78B",
                        "soft": "#2A3A33"
                },
                "status": {
                        "success": "#6FBE92",
                        "warning": "#C9A34E",
                        "danger": "#DC7266",
                        "info": "#6FA8C0"
                }
        },
    },
    'amber': {
        "name": '琥珀',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#241D16",
                        "surface": "#2B231A",
                        "raised": "#342B20",
                        "subtle": "#3D3226",
                        "inset": "#1D1711"
                },
                "border": {
                        "subtle": "#362C21",
                        "default": "#483A2C",
                        "strong": "#63503C"
                },
                "fg": {
                        "primary": "#F0E4D4",
                        "secondary": "#C4B096",
                        "muted": "#9A8768",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#E0953C",
                        "hover": "#E5A65B",
                        "active": "#C97C20",
                        "soft": "#3E3122"
                },
                "status": {
                        "success": "#7FA860",
                        "warning": "#DDA63E",
                        "danger": "#DC6B58",
                        "info": "#6FA3B8"
                }
        },
    },
    'cinnabar': {
        "name": '朱砂',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#FDF5F3",
                        "surface": "#FFFFFF",
                        "raised": "#FFFFFF",
                        "subtle": "#FBEAE6",
                        "inset": "#FCF1EE"
                },
                "border": {
                        "subtle": "#F2DDD7",
                        "default": "#E2BDB2",
                        "strong": "#C49383"
                },
                "fg": {
                        "primary": "#2C1A16",
                        "secondary": "#5E423A",
                        "muted": "#95736A",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#C0392B",
                        "hover": "#A73225",
                        "active": "#8E2A20",
                        "soft": "#F9E6E0"
                },
                "status": {
                        "success": "#468151",
                        "warning": "#9E6D19",
                        "danger": "#A61B1B",
                        "info": "#2F6E8C"
                }
        },
    },
    'frost': {
        "name": '霜灰',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#F5F5F5",
                        "surface": "#FFFFFF",
                        "raised": "#FFFFFF",
                        "subtle": "#EDEDED",
                        "inset": "#F1F1F1"
                },
                "border": {
                        "subtle": "#E8E8E8",
                        "default": "#D6D6D6",
                        "strong": "#B0B0B0"
                },
                "fg": {
                        "primary": "#1F1F1F",
                        "secondary": "#4D4D4D",
                        "muted": "#7A7A7A",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#4A5568",
                        "hover": "#3D4656",
                        "active": "#313844",
                        "soft": "#E9ECF0"
                },
                "status": {
                        "success": "#3F7A4E",
                        "warning": "#9E6D14",
                        "danger": "#B03A3A",
                        "info": "#3B6E8F"
                }
        },
    },
    'neon': {
        "name": '霓虹',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#0B0714",
                        "surface": "#140D24",
                        "raised": "#1C1333",
                        "subtle": "#261A45",
                        "inset": "#080512"
                },
                "border": {
                        "subtle": "#251A42",
                        "default": "#38265F",
                        "strong": "#553A88"
                },
                "fg": {
                        "primary": "#F2E9FF",
                        "secondary": "#B9A6DB",
                        "muted": "#7E6DA3",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#00E5C7",
                        "hover": "#0AFFDF",
                        "active": "#00B29B",
                        "soft": "#0F2E2B"
                },
                "status": {
                        "success": "#39E58C",
                        "warning": "#FFC24D",
                        "danger": "#FF4D8D",
                        "info": "#4DA3FF"
                }
        },
    },
    'dragon': {
        "name": '龙纹',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#141826",
                        "surface": "#1C2233",
                        "raised": "#252D42",
                        "subtle": "#2E3852",
                        "inset": "#0F1320"
                },
                "border": {
                        "subtle": "#232B3F",
                        "default": "#38435F",
                        "strong": "#526082"
                },
                "fg": {
                        "primary": "#EDEFF6",
                        "secondary": "#B2B9CC",
                        "muted": "#7E869C",
                        "onAccent": "#121212"
                },
                "accent": {
                        "default": "#8FA9D6",
                        "hover": "#A9BDE0",
                        "active": "#6A8CC8",
                        "soft": "#2B3450"
                },
                "status": {
                        "success": "#5CB183",
                        "warning": "#D6A455",
                        "danger": "#DE7166",
                        "info": "#6BA3D8"
                }
        },
    },
    'cloud': {
        "name": '云纹',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#EAF1F5",
                        "surface": "#F8FBFD",
                        "raised": "#FFFFFF",
                        "subtle": "#DCE9F1",
                        "inset": "#E4EEF4"
                },
                "border": {
                        "subtle": "#D3E3ED",
                        "default": "#B2CBDA",
                        "strong": "#87A9BE"
                },
                "fg": {
                        "primary": "#152430",
                        "secondary": "#405968",
                        "muted": "#738C9C",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#1F5C7D",
                        "hover": "#194D69",
                        "active": "#143D55",
                        "soft": "#D3E4EF"
                },
                "status": {
                        "success": "#2E7D5A",
                        "warning": "#96701A",
                        "danger": "#A83B33",
                        "info": "#2C6A8C"
                }
        },
    },
    'meander': {
        "name": '回纹',
        "is_dark": False,
        "tokens": {
                "bg": {
                        "canvas": "#F1EAE0",
                        "surface": "#FAF7F1",
                        "raised": "#FFFFFF",
                        "subtle": "#E7DCCC",
                        "inset": "#EDE4D6"
                },
                "border": {
                        "subtle": "#E0D3C0",
                        "default": "#C3B096",
                        "strong": "#9C8365"
                },
                "fg": {
                        "primary": "#241A10",
                        "secondary": "#4E3D2B",
                        "muted": "#826F58",
                        "onAccent": "#FFFFFF"
                },
                "accent": {
                        "default": "#8A4F2A",
                        "hover": "#74411F",
                        "active": "#5C3418",
                        "soft": "#EDDDCC"
                },
                "status": {
                        "success": "#3E7048",
                        "warning": "#8A6414",
                        "danger": "#9E3428",
                        "info": "#2F6076"
                }
        },
    },
    'drift': {
        "name": '流云',
        "is_dark": True,
        "tokens": {
                "bg": {
                        "canvas": "#141826",
                        "surface": "#1C2233",
                        "raised": "#252D42",
                        "subtle": "#2E3852",
                        "inset": "#0F1320"
                },
                "border": {
                        "subtle": "#232B3F",
                        "default": "#38435F",
                        "strong": "#526082"
                },
                "fg": {
                        "primary": "#EDEFF6",
                        "secondary": "#B2B9CC",
                        "muted": "#7E869C",
                        "onAccent": "#141826"
                },
                "accent": {
                        "default": "#8FA9D6",
                        "hover": "#A6BCDF",
                        "active": "#7590BC",
                        "soft": "#2B3450"
                },
                "status": {
                        "success": "#5CB183",
                        "warning": "#D6A455",
                        "danger": "#DE7166",
                        "info": "#6BA3D8"
                }
        },
    },
}


# 默认主题
DEFAULT_THEME = "bamboo"


def get_theme(theme_id: str):
    """按 id 取主题，未知 id 回退默认主题。"""
    return THEMES.get(theme_id) or THEMES[DEFAULT_THEME]


def apply_theme(style, theme_id: str):
    """
    把主题 token 应用到 ttk.Style（clam 主题），并返回取色用的 palette 字典。

    Tkinter 无法实现皮肤规范里的圆角 / 阴影 / 底纹纹理（这些是 CSS 属性），
    本实现只落实「配色 token」维度，圆角与阴影降级为纯色平面，已在交付说明中如实标注。
    """
    th = get_theme(theme_id)
    t = th["tokens"]
    bg, fg, ac, bd, st = t["bg"], t["fg"], t["accent"], t["border"], t["status"]

    palette = {
        "canvas": bg["canvas"],
        "surface": bg["surface"],
        "raised": bg["raised"],
        "subtle": bg["subtle"],
        "text": fg["primary"],
        "text_secondary": fg["secondary"],
        "text_muted": fg["muted"],
        "on_accent": fg["onAccent"],
        "accent": ac["default"],
        "accent_hover": ac["hover"],
        "accent_active": ac["active"],
        "accent_soft": ac["soft"],
        "border": bd["default"],
        "border_strong": bd["strong"],
        "danger": st["danger"],
        "success": st["success"],
        "warning": st["warning"],
        "info": st["info"],
        # 日志区：暗色主题用深色底，亮色主题用白底
        "log_bg": bg["inset"] if th.get("is_dark") else bg["raised"],
        "log_fg": fg["primary"],
    }

    style.theme_use("clam")

    # 全局默认
    style.configure(
        ".",
        background=bg["canvas"],
        foreground=fg["primary"],
        fieldbackground=bg["raised"],
        bordercolor=bd["default"],
        lightcolor=bg["canvas"],
        darkcolor=bg["canvas"],
        troughcolor=bg["subtle"],
        focuscolor=ac["default"],
    )

    # 框架 / 标签
    style.configure("TFrame", background=bg["canvas"])
    style.configure("Panel.TFrame", background=bg["surface"])
    style.configure("TLabel", background=bg["canvas"], foreground=fg["primary"])
    style.configure("Panel.TLabel", background=bg["surface"], foreground=fg["primary"])
    style.configure(
        "Title.TLabel",
        background=bg["canvas"],
        foreground=fg["primary"],
        font=("Microsoft YaHei", 14, "bold"),
    )
    style.configure("Muted.TLabel", background=bg["canvas"], foreground=fg["muted"])
    style.configure("Status.TLabel", background=bg["canvas"], foreground=fg["secondary"])

    # 普通按钮
    style.configure(
        "TButton",
        background=bg["raised"],
        foreground=fg["primary"],
        bordercolor=bd["default"],
        padding=(14, 6),
    )
    style.map(
        "TButton",
        background=[("active", ac["soft"]), ("pressed", ac["soft"])],
        foreground=[("disabled", fg["muted"])],
    )

    # 主操作按钮（强调色）
    style.configure(
        "Accent.TButton",
        background=ac["default"],
        foreground=fg["onAccent"],
        bordercolor=ac["default"],
        padding=(14, 6),
    )
    style.map(
        "Accent.TButton",
        background=[
            ("active", ac["hover"]),
            ("pressed", ac["active"]),
            ("disabled", bd["subtle"]),
        ],
        foreground=[("disabled", fg["muted"])],
        bordercolor=[("disabled", bd["subtle"])],
    )

    # 危险按钮（停止）：禁用态灰底灰字，启用态红底 + onAccent 文字（对比清晰）
    style.configure(
        "Danger.TButton",
        background=st["danger"],
        foreground=fg["onAccent"],
        bordercolor=st["danger"],
        padding=(14, 6),
    )
    style.map(
        "Danger.TButton",
        background=[
            ("active", st["danger"]),
            ("pressed", st["danger"]),
            ("disabled", bd["subtle"]),
        ],
        foreground=[
            ("active", fg["onAccent"]),
            ("disabled", fg["muted"]),
        ],
        bordercolor=[("disabled", bd["subtle"])],
    )

    # 滚动条（日志区用，随主题变色）
    style.configure(
        "Vertical.TScrollbar",
        background=bg["raised"],
        troughcolor=bg["subtle"],
        arrowcolor=fg["secondary"],
        bordercolor=bd["subtle"],
        relief="flat",
    )

    # 下拉框 / 输入框
    style.configure(
        "TCombobox",
        fieldbackground=bg["raised"],
        background=bg["raised"],
        foreground=fg["primary"],
        arrowcolor=fg["secondary"],
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", bg["raised"])],
        foreground=[("readonly", fg["primary"])],
    )
    style.configure(
        "TEntry",
        fieldbackground=bg["raised"],
        foreground=fg["primary"],
        insertcolor=fg["primary"],
    )

    return palette

