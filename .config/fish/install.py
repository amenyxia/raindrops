"""fish tool installer — lives next to the fish dotfiles.

Exposes:
  NAME / DESCRIPTION
  collect_options(ctx)  -> no-dependency prompters (fallback)
  install(ctx, options) -> deploys
  SCREEN                -> Textual screen (polished TUI)
"""
import os
import shutil
import time

import tuitui

NAME = "fish"
DESCRIPTION = "fish config.fish + functions (greeting/mkcd/extract/gs)"

FUNCS = ["fish_greeting", "mkcd", "extract", "gs"]

# Generic option model consumed by the Textual TUI (and the no-dep fallback).
# "functions" is multi-select; "starship_line" stores "1" (on) / "2" (off).
OPTIONS = [
    {"key": "functions", "label": "Functions to install",
     "help": "Choose which fish helper functions to install (multi-select)",
     "choices": FUNCS, "multi": True, "default": list(FUNCS)},
    {"key": "starship_line", "label": "Starship line",
     "help": "Whether the fish config sources a starship line (starship init fish | source)",
     "choices": ["1", "2"], "labels": {"1": "on", "2": "off"}, "default": "1"},
]


def collect_options(ctx):
    print()
    print("fish · pick functions to install (space-separated numbers, or 'all')")
    for i, f in enumerate(FUNCS, 1):
        print(f"  {i}) {f}")
    pick_str = tuitui.ask("functions: ", "all")
    ss = tuitui.ask("Starship line (starship init fish | source):  1) on   2) off  : ", "1")

    if pick_str == "all":
        chosen = FUNCS
    else:
        chosen = []
        for tok in pick_str.split():
            if tok.isdigit() and 1 <= int(tok) <= len(FUNCS):
                chosen.append(FUNCS[int(tok) - 1])
    return {"functions": chosen, "starship_line": ss}


def install(ctx, options=None):
    options = options or {"functions": list(FUNCS), "starship_line": "1"}
    chosen = options.get("functions", list(FUNCS))
    ss = options.get("starship_line", "1")
    src_dir = os.path.join(ctx.repo, ".config", "fish")
    dest_dir = os.path.join(ctx.home, ".config", "fish")
    fn_dir = os.path.join(dest_dir, "functions")
    os.makedirs(fn_dir, exist_ok=True)

    cfg_dest = os.path.join(dest_dir, "config.fish")
    _backup(cfg_dest)
    txt = open(os.path.join(src_dir, "config.fish"), encoding="utf-8").read()
    if ss == "2":
        txt = "\n".join(
            ("# " + l if l.startswith("starship init fish") else l)
            for l in txt.splitlines()
        )
    with open(cfg_dest, "w", encoding="utf-8") as f:
        f.write(txt + "\n")

    for fn in chosen:
        shutil.copyfile(os.path.join(src_dir, "functions", f"{fn}.fish"),
                        os.path.join(fn_dir, f"{fn}.fish"))
    print(f"  ✓ fish config.fish + {len(chosen)} function(s) (starship line: {ss})")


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
