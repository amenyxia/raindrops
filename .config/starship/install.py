"""starship tool installer — lives next to the starship dotfiles.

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

NAME = "starship"
DESCRIPTION = "Starship prompt (profile picker; wires PowerShell/mobile)"

# Generic option model consumed by the Textual TUI (and the no-dep fallback).
OPTIONS = [
    {"key": "profile", "label": "Profile",
     "help": "Pick a starship profile: default (full), minimal, or mobile (compact for phones)",
     "choices": ["default", "minimal", "mobile"], "default": "default"},
]


def collect_options(ctx):
    print()
    print("starship · pick a profile")
    profile, _ = tuitui.pick("1) default   2) minimal   3) mobile  : ",
                              ["default", "minimal", "mobile"], default=1)
    return {"profile": profile}


def install(ctx, options=None):
    options = options or {}
    profile = options.get("profile", "default")
    src_dir = os.path.join(ctx.repo, ".config", "starship")
    dest_dir = os.path.join(ctx.home, ".config")
    os.makedirs(dest_dir, exist_ok=True)
    _backup(os.path.join(dest_dir, "starship.toml"))
    shutil.copyfile(os.path.join(src_dir, "starship.toml"),
                     os.path.join(dest_dir, "starship.toml"))
    print("  ✓ starship.toml")

    if profile == "mobile":
        _wire_mobile(ctx)
    if ctx.os == "windows":
        _wire_powershell(ctx)
    print(f"starship installed (profile: {profile}).")


def _backup(path):
    if os.path.exists(path):
        ts = time.strftime("%Y%m%d_%H%M%S")
        bak = f"{path}.bak.{ts}"
        shutil.copyfile(path, bak)
        print(f"  ↺ backed up {os.path.basename(bak)}")
        return bak
    return None


def _wire_mobile(ctx):
    fish_cfg = os.path.join(ctx.home, ".config", "fish", "config.fish")
    if os.path.exists(fish_cfg):
        txt = open(fish_cfg, encoding="utf-8").read()
        if "STARSHIP_PROFILE mobile" not in txt:
            lines = []
            for line in txt.splitlines():
                if line.startswith("starship init fish"):
                    lines.append("set -gx STARSHIP_PROFILE mobile")
                lines.append(line)
            with open(fish_cfg, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
            print("  ✓ set STARSHIP_PROFILE=mobile in fish")
    else:
        rc = os.path.join(ctx.home, ".bashrc")
        line = "export STARSHIP_PROFILE=mobile"
        existing = open(rc, encoding="utf-8").read().splitlines() if os.path.exists(rc) else []
        if line not in existing:
            with open(rc, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        print("  ✓ set STARSHIP_PROFILE=mobile in .bashrc")


def _wire_powershell(ctx):
    prof_dir = os.path.join(ctx.home, "Documents", "PowerShell", "Microsoft", "Windows", "PowerShell")
    os.makedirs(prof_dir, exist_ok=True)
    prof = os.path.join(prof_dir, "Profile.ps1")
    line = "Invoke-Expression (starship init powershell)"
    existing = open(prof, encoding="utf-8").read().splitlines() if os.path.exists(prof) else []
    if line not in existing:
        with open(prof, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print("  ✓ wired starship into the PowerShell profile")


# The Textual TUI lives in the top-level install.py and reads this
# module's OPTIONS model; nothing here needs to import Textual directly.
SCREEN = None
