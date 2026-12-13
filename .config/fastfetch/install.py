"""fastfetch installer."""
import base64
import json
import os
import re
import shutil
import struct
import subprocess
import urllib.request

from lib import themes

NAME = "fastfetch"
DESCRIPTION = "fastfetch configs (OS PNG / ASCII logos, theme colors, boxed or plain)"
PLATFORMS = {"linux", "macos", "android", "windows"}

SOFTWARE = {
    "os", "host", "kernel", "uptime", "packages", "shell",
    "de", "wm", "terminal", "terminalfont",
}
HARDWARE = {
    "display", "cpu", "gpu", "memory", "swap", "disk",
    "battery", "poweradapter",
}
PRESETS = {
    "full": None,
    "medium": SOFTWARE | HARDWARE,
    "compact-hardware": HARDWARE,
    "compact-software": SOFTWARE,
}

LABELS = {
    "title": "User", "os": "OS", "host": "Host", "kernel": "Kernel",
    "uptime": "Uptime", "packages": "Packages", "shell": "Shell",
    "de": "DE", "wm": "WM", "wmtheme": "WM Theme", "theme": "Theme",
    "icons": "Icons", "font": "Font", "cursor": "Cursor",
    "terminal": "Terminal", "terminalfont": "TermFont", "display": "Display",
    "cpu": "CPU", "gpu": "GPU", "memory": "Memory", "swap": "Swap",
    "disk": "Disk", "battery": "Battery", "poweradapter": "Power",
    "localip": "Local IP", "locale": "Locale", "colors": "Colors",
}

DASHBOARD_PNG = "https://cdn.jsdelivr.net/gh/homarr-labs/dashboard-icons@main/png/{name}.png"
OS_LOGOS_PNG = "https://cdn.jsdelivr.net/gh/egoistdeveloper/operating-system-logos@master/src/128x128/{code}.png"
GRUB_PNG = "https://cdn.jsdelivr.net/gh/vinceliuice/grub2-themes@master/assets/assets-color/icons-4k/{name}.png"

DISTRO_LOGO_URLS = {
    # Arch family
    "cachyos": DASHBOARD_PNG.format(name="cachyos-linux"),
    "arch": DASHBOARD_PNG.format(name="arch-linux"),
    "archlinux": DASHBOARD_PNG.format(name="arch-linux"),
    "archarm": DASHBOARD_PNG.format(name="arch-linux"),
    "manjaro": DASHBOARD_PNG.format(name="manjaro-linux"),
    "endeavouros": DASHBOARD_PNG.format(name="endeavouros-linux"),
    "garuda": DASHBOARD_PNG.format(name="garuda-linux"),
    "artix": DASHBOARD_PNG.format(name="artix"),
    "arcolinux": GRUB_PNG.format(name="arcolinux"),
    "archcraft": GRUB_PNG.format(name="archcraft"),
    "steamos": GRUB_PNG.format(name="steamos"),
    "kaos": GRUB_PNG.format(name="kaos"),
    # Debian / Ubuntu family
    "debian": DASHBOARD_PNG.format(name="debian-linux"),
    "ubuntu": DASHBOARD_PNG.format(name="ubuntu-linux"),
    "kubuntu": DASHBOARD_PNG.format(name="kubuntu-linux"),
    "lubuntu": DASHBOARD_PNG.format(name="lubuntu-linux"),
    "xubuntu": DASHBOARD_PNG.format(name="xubuntu-linux"),
    "linuxmint": DASHBOARD_PNG.format(name="linux-mint"),
    "lmde": DASHBOARD_PNG.format(name="linux-mint"),
    "pop": GRUB_PNG.format(name="pop-os"),
    "mx": GRUB_PNG.format(name="mx-linux"),
    "elementary": GRUB_PNG.format(name="elementary"),
    "elementaryos": GRUB_PNG.format(name="elementary"),
    "neon": GRUB_PNG.format(name="neon"),
    "parrot": GRUB_PNG.format(name="parrot"),
    "zorin": DASHBOARD_PNG.format(name="zorin-linux"),
    "kali": DASHBOARD_PNG.format(name="kali-linux"),
    "devuan": DASHBOARD_PNG.format(name="devuan"),
    "deepin": OS_LOGOS_PNG.format(code="DEE"),
    "knoppix": OS_LOGOS_PNG.format(code="KNO"),
    "regolith": GRUB_PNG.format(name="regolith"),
    "siduction": GRUB_PNG.format(name="siduction"),
    "raspbian": DASHBOARD_PNG.format(name="raspberry-pi"),
    "armbian": DASHBOARD_PNG.format(name="armbian"),
    "dietpi": DASHBOARD_PNG.format(name="dietpi"),
    "peppermint": DASHBOARD_PNG.format(name="peppermint"),
    "proxmox": DASHBOARD_PNG.format(name="proxmox"),
    "endless": DASHBOARD_PNG.format(name="endless"),
    # Red Hat / Fedora family
    "fedora": DASHBOARD_PNG.format(name="fedora"),
    "nobara": GRUB_PNG.format(name="nobara"),
    "rhel": DASHBOARD_PNG.format(name="redhat-linux"),
    "almalinux": DASHBOARD_PNG.format(name="alma-linux"),
    "rocky": DASHBOARD_PNG.format(name="rocky-linux"),
    "centos": DASHBOARD_PNG.format(name="centos"),
    "ol": DASHBOARD_PNG.format(name="oracle"),
    "azurelinux": DASHBOARD_PNG.format(name="azure-linux"),
    "mariner": DASHBOARD_PNG.format(name="azure-linux"),
    "mageia": OS_LOGOS_PNG.format(code="MAG"),
    "mandriva": OS_LOGOS_PNG.format(code="MDR"),
    "pclinuxos": OS_LOGOS_PNG.format(code="PCL"),
    # SUSE family
    "suse": DASHBOARD_PNG.format(name="opensuse"),
    "opensuse": DASHBOARD_PNG.format(name="opensuse"),
    "opensuse-tumbleweed": DASHBOARD_PNG.format(name="opensuse"),
    "opensuse-leap": DASHBOARD_PNG.format(name="opensuse"),
    "opensuse-microos": DASHBOARD_PNG.format(name="opensuse"),
    "opensuse-slowroll": DASHBOARD_PNG.format(name="opensuse"),
    "sles": DASHBOARD_PNG.format(name="opensuse"),
    # Independent / other Linux distros
    "alpine": DASHBOARD_PNG.format(name="alpine-linux"),
    "postmarketos": DASHBOARD_PNG.format(name="postmarketos"),
    "chimera": DASHBOARD_PNG.format(name="chimera-linux"),
    "void": DASHBOARD_PNG.format(name="void-linux"),
    "gentoo": DASHBOARD_PNG.format(name="gentoo-linux"),
    "solus": DASHBOARD_PNG.format(name="solus"),
    "nixos": DASHBOARD_PNG.format(name="nixos"),
    "guix": DASHBOARD_PNG.format(name="gnu-guix"),
    "slackware": OS_LOGOS_PNG.format(code="SLW"),
    "puppy": DASHBOARD_PNG.format(name="puppy-linux"),
    "openwrt": DASHBOARD_PNG.format(name="openwrt"),
    "batocera": DASHBOARD_PNG.format(name="batocera-linux"),
    # BSDs & other
    "freebsd": OS_LOGOS_PNG.format(code="BSD"),
    "ghostbsd": OS_LOGOS_PNG.format(code="BSD"),
    "openbsd": OS_LOGOS_PNG.format(code="OBS"),
    "netbsd": OS_LOGOS_PNG.format(code="NBS"),
    "dragonfly": OS_LOGOS_PNG.format(code="DFB"),
    "haiku": DASHBOARD_PNG.format(name="haiku"),
    # Generic / non-Linux
    "linux": DASHBOARD_PNG.format(name="linux"),
    "macos": DASHBOARD_PNG.format(name="apple-light"),
    "android": DASHBOARD_PNG.format(name="android"),
    "windows": DASHBOARD_PNG.format(name="windows-11"),
}

OPTIONS = [
    {
        "key": "logo",
        "label": "Logo source",
        "help": "OS PNG downloads only your matching distro logo; ASCII and custom work in any terminal",
        "choices": ["os-png", "auto", "raindrops-ascii", "custom"],
        "labels": {
            "os-png": "os-png (download matching distro PNG for Kitty, auto ASCII fallback)",
            "auto": "auto (built-in OS ASCII logo)",
            "raindrops-ascii": "raindrops-ascii (rotating theme-colored ASCII pack)",
            "custom": "custom (rotate your own files in ~/.config/fastfetch/logos/custom/)",
        },
        "default": "os-png",
        "default_by_os": {"windows": "auto", "android": "auto"},
    },
    {
        "key": "colors",
        "label": "Colors",
        "help": "Use the selected color theme or fastfetch defaults",
        "choices": ["theme", "default"],
        "labels": {
            "theme": "selected theme palette",
            "default": "fastfetch default colors",
        },
        "default": "theme",
    },
    {
        "key": "modules",
        "label": "Modules",
        "help": "Which system info modules to include",
        "choices": ["medium", "full", "compact-hardware", "compact-software"],
        "labels": {
            "medium": "medium (core software + hardware)",
            "full": "full (all modules)",
            "compact-hardware": "compact hardware only",
            "compact-software": "compact software only",
        },
        "default": "medium",
    },
    {
        "key": "style",
        "label": "Layout style",
        "help": "Two-column box, single outer box, key-column box, or plain",
        "choices": ["boxed", "outer-box", "keys-only", "plain"],
        "labels": {
            "boxed": "boxed (two-column frame around keys and values)",
            "outer-box": "outer-box (single outer frame only)",
            "keys-only": "keys-only (frame around the key column only)",
            "plain": "plain (icon + label: value)",
        },
        "default": "boxed",
    },
]


def _strip_comments(text):
    out, in_str, i, n = [], False, 0, len(text)
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == '"' and (i == 0 or text[i - 1] != "\\"):
                in_str = False
            i += 1
        elif c == '"':
            in_str = True
            out.append(c)
            i += 1
        elif c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j == -1 else j
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _load_jsonc(path):
    with open(path, encoding="utf-8") as f:
        return json.loads(_strip_comments(f.read()))


def _resolve_logo_url(ctx, distro):
    """Match exact distro first, then base distro from ID_LIKE, then OS/linux."""
    for cand in [distro, *getattr(ctx, "distro_like", []), ctx.os, "linux"]:
        if cand in DISTRO_LOGO_URLS:
            return cand, DISTRO_LOGO_URLS[cand]
    return "linux", DISTRO_LOGO_URLS["linux"]


def _write_kitty_raw(png_bytes, dest_path, cols=36):
    """Pre-encode a PNG as inline Kitty graphics (t=d) for fastfetch --logo-type raw.

    Omits r= so Kitty preserves the PNG's exact native aspect ratio, uses C=1 so the cursor
    stays at the top-left of the image, then emits exact newlines to match fastfetch's height.
    Works both locally and over SSH in Kitty/Ghostty/WezTerm with zero ImageMagick dependency.
    """
    w, h = struct.unpack(">II", png_bytes[16:24])
    rows = max(1, round(cols * (h / max(w, 1)) / 2.15))
    b64 = base64.b64encode(png_bytes).decode("ascii")
    chunks = [b64[i:i + 4096] for i in range(0, len(b64), 4096)]
    parts = []
    for idx, ch in enumerate(chunks):
        more = 1 if idx < len(chunks) - 1 else 0
        if idx == 0:
            parts.append(f"\033_Ga=T,f=100,t=d,C=1,c={cols},m={more};{ch}\033\\")
        else:
            parts.append(f"\033_Gm={more};{ch}\033\\")
    if rows > 1:
        parts.append("\n" * (rows - 1))
    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
    with open(dest_path, "w", encoding="ascii", newline="\n") as f:
        f.write("".join(parts))
    return rows


def _download_os_logo(ctx, distro, dest_path, kitty_raw_path=None):
    matched, url = _resolve_logo_url(ctx, distro)
    if ctx.dry_run:
        ctx.log(f"  ✓ [dry-run] would download {matched} PNG ({url}) -> {ctx.short_path(dest_path)}")
        return 18
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "raindrops/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        if not data.startswith(b"\x89PNG"):
            raise ValueError("response is not a valid PNG")
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        with open(dest_path, "wb") as f:
            f.write(data)
        rows = 18
        if kitty_raw_path:
            rows = _write_kitty_raw(data, kitty_raw_path, cols=36)
        ctx.log(f"  ✓ downloaded {matched} logo -> {ctx.short_path(dest_path)}")
        return rows
    except Exception as exc:
        ctx.log(f"  ! could not download {matched} logo ({exc}); falling back to auto ASCII")
        return 0


def _sgr(hex_str):
    r, g, b = themes.hex_to_rgb(hex_str)
    return f"38;2;{r};{g};{b}"


def _apply_boxed_style(cfg, box_mode, theme):
    key_w = 12
    val_w = 58
    outer_w = key_w + 1 + val_w

    if theme is not None:
        border_color = _sgr(theme["secondary"])
        key_color = _sgr(theme["accent"])
        title_color = _sgr(theme["error"])
        ansi_border = f"\u001b[{border_color}m"
    else:
        border_color = "keys"
        key_color = "keys"
        title_color = "title"
        ansi_border = "\u001b[90m"

    display = cfg.setdefault("display", {})
    display["key"] = {"type": "string"}

    if box_mode in ("boxed", "outer-box"):
        display["separator"] = ""
        # Save cursor after key column, jump right to draw closing '│', then restore
        display["constants"] = [f"\u001b[s\u001b[{val_w}C{ansi_border}│\u001b[u"]
        right_rail = "{$1} "
    else:
        display["separator"] = " "
        display.pop("constants", None)
        right_rail = ""

    def _rule(left, mid, right, section_title=None):
        if box_mode == "keys-only":
            return {"type": "custom", "key": f"{{#{border_color}}}{left}{'─' * key_w}{right}"}
        if box_mode == "outer-box":
            if section_title:
                rem = max(outer_w - len(f"─ {section_title} "), 1)
                bar = f"─ {{#{key_color}}}{section_title}{{#{border_color}}} {'─' * rem}"
            else:
                bar = "─" * outer_w
            return {"type": "custom", "key": f"{{#{border_color}}}{left}{bar}{right}"}
        if section_title:
            rem = max(val_w - len(f"─ {section_title} "), 1)
            val_bar = f"─ {{#{key_color}}}{section_title}{{#{border_color}}} {'─' * rem}"
        else:
            val_bar = "─" * val_w
        return {"type": "custom", "key": f"{{#{border_color}}}{left}{'─' * key_w}{mid}{val_bar}{right}"}

    raw_mods = [
        m for m in cfg.get("modules", [])
        if isinstance(m, dict) and m.get("type") not in ("separator", "custom")
    ]

    def fmt_mod(m):
        t = m.get("type", "")
        label = LABELS.get(t, t.capitalize())[:8].ljust(8)
        color = title_color if t == "title" else key_color
        icon = m.get("keyIcon", "•")
        if box_mode == "outer-box":
            m["key"] = f"{{#{border_color}}}│ {{#{color}}}{icon} {label}  {right_rail}"
        else:
            m["key"] = f"{{#{border_color}}}│ {{#{color}}}{icon} {label} {{#{border_color}}}│{right_rail}"
        if t == "title":
            m["format"] = "{user-name-colored}@{host-name-colored}"
        return m

    title_mods = [fmt_mod(m) for m in raw_mods if m.get("type") == "title"]
    sw_mods = [fmt_mod(m) for m in raw_mods if m.get("type") not in HARDWARE and m.get("type") not in ("title", "colors")]
    hw_mods = [fmt_mod(m) for m in raw_mods if m.get("type") in HARDWARE]
    color_mods = [fmt_mod(m) for m in raw_mods if m.get("type") == "colors"]

    sections = [
        (name, mods)
        for name, mods in ((None, title_mods), ("System", sw_mods), ("Hardware", hw_mods), ("Palette", color_mods))
        if mods
    ]

    framed = []
    for idx, (sec_name, mods) in enumerate(sections):
        framed.append(_rule("╭", "┬", "╮", sec_name) if idx == 0 else _rule("├", "┼", "┤", sec_name))
        framed.extend(mods)
    framed.append(_rule("╰", "┴", "╯"))
    cfg["modules"] = framed


def _probe_flag(flag):
    try:
        res = subprocess.run(
            ["fastfetch", "--help", flag],
            capture_output=True,
            text=True,
            timeout=3,
        )
        out = (res.stdout or "") + (res.stderr or "")
        return f"--{flag}" in out and "Error:" not in out
    except (OSError, subprocess.SubprocessError):
        return False


def _detect_fastfetch():
    """Detect installed fastfetch version and supported logo-cache flag."""
    if not shutil.which("fastfetch"):
        return {"version": None, "version_str": None, "cache_key": None}

    ver = None
    ver_str = None
    try:
        res = subprocess.run(["fastfetch", "--version"], capture_output=True, text=True, timeout=3)
        m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", res.stdout or "")
        if m:
            ver = (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0))
            ver_str = ".".join(str(x) for x in ver)
    except (OSError, subprocess.SubprocessError):
        pass

    cache_key = None
    if _probe_flag("logo-cache"):
        cache_key = "cache"
    elif _probe_flag("logo-recache"):
        cache_key = "recache"

    return {"version": ver, "version_str": ver_str, "cache_key": cache_key}


def _configure(cfg, is_kitty, distro, logo, colors, modules, style, theme=None, kitty_rows=0, ff_info=None):
    ff_info = ff_info or {"version": None, "version_str": None, "cache_key": None}

    active_theme = (theme or themes.get_theme()) if colors in ("theme", "starship") else None

    if active_theme is not None:
        cfg.setdefault("display", {})["color"] = {
            "keys": _sgr(active_theme["accent"]),
            "title": _sgr(active_theme["error"]),
            "output": _sgr(active_theme["text"]),
            "separator": _sgr(active_theme["secondary"]),
        }
    else:
        cfg.setdefault("display", {}).pop("color", None)

    ascii_colors = (
        {"1": _sgr(active_theme["accent"]), "2": _sgr(active_theme["highlight"])}
        if active_theme
        else {}
    )
    if logo == "raindrops-ascii":
        cfg["logo"] = {
            "type": "file",
            "source": "~/.config/fastfetch/logos/ascii/raincloud.txt",
            "color": ascii_colors,
            "padding": {"top": 1, "left": 0, "right": 3},
        }
    elif logo in ("os-png", "fixed") and is_kitty and kitty_rows > 0:
        cfg["logo"] = {
            "type": "raw",
            "source": f"~/.config/fastfetch/logos/{distro}.kitty",
            "width": 36,
            "height": kitty_rows,
            "padding": {"top": 0, "left": 0, "right": 3},
        }
    else:
        cfg["logo"] = {
            "type": "auto",
            "padding": {"top": 0, "left": 0, "right": 2},
        }
        if ascii_colors:
            cfg["logo"]["color"] = ascii_colors

    keep_set = PRESETS.get(modules)
    if keep_set is not None:
        keep_all = keep_set | {"title", "separator", "colors"}
        cfg["modules"] = [
            m for m in cfg.get("modules", [])
            if (isinstance(m, dict) and m.get("type") in keep_all) or m == "break"
        ]

    if style in ("boxed", "outer-box", "keys-only"):
        _apply_boxed_style(cfg, box_mode=style, theme=active_theme)

    return cfg


def install(ctx, options=None):
    options = options or {}
    default_logo = "auto" if ctx.os in ("windows", "android") else "os-png"
    logo = options.get("logo", default_logo)
    colors = options.get("colors", "theme")
    modules = options.get("modules", "medium")
    style = options.get("style", "boxed")
    theme = getattr(ctx, "theme", None) or themes.get_theme()
    distro = getattr(ctx, "distro", ctx.os)
    ff_info = _detect_fastfetch()

    src_dir = os.path.join(ctx.repo, ".config", "fastfetch")
    dest_dir = os.path.join(ctx.config_dir, "fastfetch")
    logos_dir = os.path.join(dest_dir, "logos")

    kitty_rows = 0
    if logo in ("os-png", "fixed"):
        kitty_rows = _download_os_logo(
            ctx,
            distro,
            os.path.join(logos_dir, f"{distro}.png"),
            kitty_raw_path=os.path.join(logos_dir, f"{distro}.kitty"),
        )

    ascii_dest_dir = os.path.join(logos_dir, "ascii")
    if logo == "raindrops-ascii":
        ascii_src_dir = os.path.join(src_dir, "ascii")
        if os.path.isdir(ascii_src_dir):
            for fname in sorted(os.listdir(ascii_src_dir)):
                if fname.endswith(".txt"):
                    ctx.copy_file(os.path.join(ascii_src_dir, fname), os.path.join(ascii_dest_dir, fname), backup=False)

    custom_dir = os.path.join(logos_dir, "custom")
    if logo == "custom":
        ctx.write_file(
            os.path.join(custom_dir, "README.md"),
            "# Custom Fastfetch Logos\n\n"
            "Drop .png, .jpg, .webp, or .txt files here.\n"
            "fish_greeting will pick one at random on shell startup.\n",
            backup=False,
        )

    kitty = _configure(
        _load_jsonc(os.path.join(src_dir, "config.jsonc")),
        True, distro, logo, colors, modules, style, theme=theme, kitty_rows=kitty_rows, ff_info=ff_info,
    )
    nokitty = _configure(
        _load_jsonc(os.path.join(src_dir, "config.nokitty.jsonc")),
        False, distro, logo, colors, modules, style, theme=theme, kitty_rows=kitty_rows, ff_info=ff_info,
    )

    kitty_json = json.dumps(kitty, indent=2, ensure_ascii=False) + "\n"
    nokitty_json = json.dumps(nokitty, indent=2, ensure_ascii=False) + "\n"

    ctx.write_file(os.path.join(dest_dir, "config.jsonc"), kitty_json, backup=True)
    if nokitty_json != kitty_json:
        ctx.write_file(os.path.join(dest_dir, "config.nokitty.jsonc"), nokitty_json, backup=True)

    marker = os.path.join(dest_dir, ".random-dir")
    if logo == "raindrops-ascii":
        ctx.write_file(marker, ascii_dest_dir + "\n", backup=False)
    elif logo == "custom":
        ctx.write_file(marker, custom_dir + "\n", backup=False)
    elif os.path.exists(marker) and not ctx.dry_run:
        os.remove(marker)

    ver_note = f", fastfetch {ff_info['version_str']}" if ff_info["version_str"] else ""
    ctx.log(
        f"fastfetch ready (distro: {distro}, logo: {logo}, colors: {colors}, "
        f"modules: {modules}, style: {style}{ver_note})."
    )
