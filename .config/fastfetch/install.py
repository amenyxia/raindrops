"""fastfetch tool installer — lives next to the fastfetch dotfiles.

Exposes:
  NAME / DESCRIPTION
  collect_options(ctx)  -> no-dependency prompters (fallback)
  install(ctx, options) -> deploys
  SCREEN                -> Textual screen (polished TUI)
"""
import json
import os
import shutil
import time

import tuitui

NAME = "fastfetch"
DESCRIPTION = "fastfetch configs (logo route, starship colors, compact modules)"

# Module presets: full = everything; medium = hardware + software;
# compact-hardware / compact-software are the individual buckets.
HARDWARE = {"cpu", "gpu", "memory", "swap", "disk", "battery", "poweradapter", "display"}
SOFTWARE = {"os", "kernel", "host", "uptime", "packages", "shell", "de", "wm", "terminal", "terminalfont"}
MEDIUM = HARDWARE | SOFTWARE
PRESETS = {
    "full": None,                # no filter — keep every module
    "medium": MEDIUM,           # hardware + software
    "compact-hardware": HARDWARE,
    "compact-software": SOFTWARE,
}

# Generic option model consumed by the Textual TUI (and the no-dep fallback).
OPTIONS = [
    {"key": "logo", "label": "Logo",
     "help": "Which logo: auto (detect OS), a random set, or fixed per-OS",
     "choices": ["auto", "random", "fixed"],
     "labels": {"auto": "auto OS logo", "random": "random set", "fixed": "fixed per-OS"},
     "default": "fixed"},
    {"key": "colors", "label": "Colors",
     "help": "Match fastfetch colors to your starship theme, or use the default palette",
     "choices": ["starship", "default"],
     "labels": {"starship": "starship palette"},
     "default": "starship"},
    {"key": "modules", "label": "Modules",
     "help": "Which fastfetch module preset to write into the config",
     "choices": ["full", "medium", "compact-hardware", "compact-software"],
     "labels": {"full": "full — every module",
                 "medium": "medium — hardware + software",
                 "compact-hardware": "compact hardware only",
                 "compact-software": "compact software only"},
     "default": "medium"},
]


def _strip_comments(t):
    out, in_str, i, n = [], False, 0, len(t)
    while i < n:
        c = t[i]
        if in_str:
            out.append(c)
            if c == '"' and (i == 0 or t[i - 1] != '\\'):
                in_str = False
            i += 1
        elif c == '"':
            in_str = True
            out.append(c)
            i += 1
        elif c == '/' and i + 1 < n and t[i + 1] == '/':
            j = t.find('\n', i)
            i = n if j == -1 else j
        else:
            out.append(c)
            i += 1
    return ''.join(out)


def _load_jsonc(path):
    return json.loads(_strip_comments(open(path, encoding='utf-8').read()))


def _dump_jsonc(cfg, path):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def collect_options(ctx):
    print()
    print("fastfetch · pick options")
    logo, _ = tuitui.pick("Logo:  1) auto OS logo   2) random set   3) fixed per-OS logo  : ",
                            ["auto", "random", "fixed"], default=3)
    colors, _ = tuitui.pick("Colors:  1) starship palette   2) default  : ",
                             ["starship", "default"], default=1)
    modules, _ = tuitui.pick(
        "Modules:  1) full   2) medium   3) compact-hardware   4) compact-software  : ",
        ["full", "medium", "compact-hardware", "compact-software"], default=2)
    return {"logo": logo, "colors": colors, "modules": modules}


def install(ctx, options=None):
    options = options or {"logo": "fixed", "colors": "starship", "modules": "medium"}
    logo = options.get("logo", "fixed")
    colors = options.get("colors", "starship")
    modules = options.get("modules", "medium")
    src_dir = os.path.join(ctx.repo, ".config", "fastfetch")
    dest_dir = os.path.join(ctx.home, ".config", "fastfetch")
    os.makedirs(dest_dir, exist_ok=True)

    k_src = os.path.join(src_dir, "config.jsonc")
    n_src = os.path.join(src_dir, "config.nokitty.jsonc")
    _backup(os.path.join(dest_dir, "config.jsonc"))
    kitty = _load_jsonc(k_src)
    nokitty = _load_jsonc(n_src)

    if colors == "starship":
        for cfg in (kitty, nokitty):
            cfg.setdefault("display", {})["color"] = {
                "keys": "#769ff0", "title": "#f7768b", "output": "", "separator": "#a3aed2"
            }

    if logo == "auto":
        nokitty["logo"]["type"] = "auto"
        nokitty["logo"]["source"] = "null"
    elif logo == "random":
        nokitty["logo"]["type"] = "file"
        nokitty["logo"]["source"] = "~/.config/fastfetch/logos/*.png"

    keep_set = PRESETS.get(modules)
    if keep_set is not None:
        def keep(m):
            if isinstance(m, dict):
                return m.get("type") in keep_set
            return m in keep_set  # string module (e.g. "break")
        for cfg in (kitty, nokitty):
            cfg["modules"] = [m for m in cfg.get("modules", []) if keep(m)]

    # Nerd Font box: frame the output with real box-drawing characters
    # (╭─╮ top, ╰─╯ bottom) and give every content module a `│...│`-bordered
    # key, keeping its Nerd Font keyIcon. Only for the non-full presets
    # (full is too large to box).
    if modules != "full":
        # Key column width: just wide enough for the longest label
        # ("Display"/"Battery" = 7 chars) with a little padding.
        BOX_W = 10
        # Frame width: the top/bottom borders and the divider must be wider
        # than the keys so the frame reaches past the longest value (the
        # values render to the right of the key column, outside a same-width
        # frame). Sized so the bottom border's right edge lands on the
        # longest value's end.
        BORD_W = 55
        LABELS = {
            "os": "OS", "kernel": "Kernel", "host": "Host", "uptime": "Uptime",
            "packages": "Packages", "shell": "Shell", "de": "DE", "wm": "WM",
            "terminal": "Terminal", "terminalfont": "Font",
            "cpu": "CPU", "gpu": "GPU", "memory": "Memory", "swap": "Swap",
            "disk": "Disk", "battery": "Battery", "poweradapter": "Power",
            "display": "Display",
        }
        top = {"type": "custom", "key": "╭" + "─" * BORD_W + "╮"}
        bottom = {"type": "custom", "key": "╰" + "─" * BORD_W + "╯"}
        divider = {"type": "custom", "key": "├" + "─" * BORD_W + "┤"}
        for cfg in (kitty, nokitty):
            mods = []
            for m in cfg.get("modules", []):
                if isinstance(m, dict):
                    t = m.get("type")
                    label = LABELS.get(t, (m.get("key") or t or "").strip())
                    m["key"] = "│" + label.ljust(BOX_W) + "│"
                mods.append(m)
            if modules == "medium":
                mid = len(mods) // 2
                mods = mods[:mid] + [divider] + mods[mid:]
            cfg["modules"] = [top] + mods + [bottom]

    _dump_jsonc(kitty, os.path.join(dest_dir, "config.jsonc"))
    _dump_jsonc(nokitty, os.path.join(dest_dir, "config.nokitty.jsonc"))

    logos_dir = os.path.join(dest_dir, "logos")
    os.makedirs(logos_dir, exist_ok=True)
    for f in ["cachyos", "macos", "android", "linux", "windows"]:
        shutil.copyfile(os.path.join(src_dir, "logos", f"{f}.png"),
                         os.path.join(logos_dir, f"{f}.png"))

    if logo == "fixed":
        shutil.copyfile(os.path.join(src_dir, "logos", f"{ctx.os}.png"),
                         os.path.join(ctx.home, "logo.png"))
    print(f"fastfetch installed (OS: {ctx.os}, logo: {logo}, colors: {colors}, modules: {modules}).")


def _backup(path):
    if os.path.exists(path):
        ts = time.strftime("%Y%m%d_%H%M%S")
        bak = f"{path}.bak.{ts}"
        shutil.copyfile(path, bak)
        print(f"  ↺ backed up {os.path.basename(bak)}")
        return bak
    return None


# The Textual TUI lives in the top-level install.py and reads this
# module's OPTIONS model; nothing here needs to import Textual directly.
SCREEN = None
