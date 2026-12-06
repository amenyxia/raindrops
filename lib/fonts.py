"""Monospace Nerd Font list, local detection, and user-folder download."""
import io
import os
import shutil
import subprocess
import urllib.request
import zipfile

NERD_FONTS_BASE = "https://github.com/ryanoasis/nerd-fonts/releases/latest/download"

FONTS = [
    {
        "id": "jetbrains",
        "name": "JetBrainsMono Nerd Font",
        "archive": "JetBrainsMono.zip",
        "preferred_ttf": "JetBrainsMonoNerdFont-Regular.ttf",
    },
    {
        "id": "firacode",
        "name": "FiraCode Nerd Font",
        "archive": "FiraCode.zip",
        "preferred_ttf": "FiraCodeNerdFont-Regular.ttf",
    },
    {
        "id": "meslo",
        "name": "MesloLGS Nerd Font",
        "archive": "Meslo.zip",
        "preferred_ttf": "MesloLGSNerdFont-Regular.ttf",
    },
    {
        "id": "cascadia",
        "name": "CaskaydiaCove Nerd Font",
        "archive": "CascadiaCode.zip",
        "preferred_ttf": "CaskaydiaCoveNerdFont-Regular.ttf",
    },
    {
        "id": "fantasque",
        "name": "FantasqueSansM Nerd Font",
        "archive": "FantasqueSansMono.zip",
        "preferred_ttf": "FantasqueSansMNerdFont-Regular.ttf",
    },
    {
        "id": "hack",
        "name": "Hack Nerd Font",
        "archive": "Hack.zip",
        "preferred_ttf": "HackNerdFont-Regular.ttf",
    },
    {
        "id": "iosevka",
        "name": "Iosevka Nerd Font",
        "archive": "Iosevka.zip",
        "preferred_ttf": "IosevkaNerdFont-Regular.ttf",
    },
]

FONT_MAP = {f["id"]: f for f in FONTS}
DEFAULT_FONT_ID = "jetbrains"


def get_font(font_id=None):
    return FONT_MAP.get(font_id or DEFAULT_FONT_ID, FONTS[0])


def detect_installed_fonts():
    found = set()
    if not shutil.which("fc-list"):
        return found
    try:
        res = subprocess.run(
            ["fc-list", ":", "family"],
            capture_output=True,
            text=True,
            timeout=3,
        )
        if res.returncode != 0:
            return found
        blob = res.stdout.lower()
        for font in FONTS:
            if font["name"].lower() in blob:
                found.add(font["id"])
    except (OSError, subprocess.SubprocessError):
        pass
    return found


def install_font(ctx, font=None):
    """Download a Nerd Font ZIP into the user's local font directory."""
    font = font or getattr(ctx, "font", None) or get_font()
    url = f"{NERD_FONTS_BASE}/{font['archive']}"

    if ctx.os == "android":
        dest = os.path.join(ctx.home, ".termux", "font.ttf")
        if ctx.dry_run:
            ctx.log(f"  ✓ [dry-run] would download {font['name']} -> {ctx.short_path(dest)}")
            return True
    elif ctx.os == "macos":
        dest_dir = os.path.join(ctx.home, "Library", "Fonts")
    elif ctx.os == "windows":
        local_app = os.environ.get("LOCALAPPDATA") or os.path.join(ctx.home, "AppData", "Local")
        dest_dir = os.path.join(local_app, "Microsoft", "Windows", "Fonts")
    else:
        dest_dir = os.path.join(ctx.home, ".local", "share", "fonts", "raindrops", font["id"])

    if ctx.os != "android" and ctx.dry_run:
        ctx.log(f"  ✓ [dry-run] would download {font['name']} -> {ctx.short_path(dest_dir)}")
        return True

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "raindrops/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
    except Exception as exc:
        ctx.log(f"  ! could not download {font['name']} ({exc})")
        return False

    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            ttf_names = [
                n for n in zf.namelist()
                if n.lower().endswith((".ttf", ".otf")) and not os.path.basename(n).startswith(".")
            ]
            if not ttf_names:
                ctx.log(f"  ! no font files found in {font['archive']}")
                return False

            if ctx.os == "android":
                pick = next(
                    (n for n in ttf_names if os.path.basename(n).lower() == font["preferred_ttf"].lower()),
                    ttf_names[0],
                )
                dest = os.path.join(ctx.home, ".termux", "font.ttf")
                ctx.backup(dest)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as out:
                    out.write(zf.read(pick))
                ctx.log(f"  ✓ installed {font['name']} -> {ctx.short_path(dest)}")
                return True

            os.makedirs(dest_dir, exist_ok=True)
            count = 0
            for member in ttf_names:
                base = os.path.basename(member)
                if ctx.os != "windows" and "Windows Compatible" in base:
                    continue
                with open(os.path.join(dest_dir, base), "wb") as out:
                    out.write(zf.read(member))
                count += 1
            ctx.log(f"  ✓ installed {count} font file(s) for {font['name']} -> {ctx.short_path(dest_dir)}")
    except Exception as exc:
        ctx.log(f"  ! failed extracting {font['archive']}: {exc}")
        return False

    if ctx.os == "linux" and shutil.which("fc-cache"):
        try:
            subprocess.run(["fc-cache", "-f", dest_dir], capture_output=True, timeout=15)
        except (OSError, subprocess.SubprocessError):
            pass
    return True
