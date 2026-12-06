"""Terminal emulator installer (Kitty, Ghostty, Alacritty, WezTerm, Foot, Termux)."""
import os
import re
import shutil
import subprocess

from lib import fonts, themes

NAME = "terminal"
DESCRIPTION = "Terminal config (Kitty / Ghostty / Alacritty / WezTerm / Foot / Termux)"
PLATFORMS = {"linux", "macos", "windows", "android"}

OPACITY_VALUES = {
    "transparent": ("0.85", "1"),
    "subtle": ("0.95", "1"),
    "opaque": ("1.0", "0"),
}

TERMUX_PROPERTIES = """use-black-ui = true
bell-character = ignore
extra-keys = [ \\
  ['ESC', '/', '-', 'HOME', 'UP', 'END', 'PGUP'], \\
  ['TAB', 'CTRL', 'ALT', 'LEFT', 'DOWN', 'RIGHT', 'PGDN'] \\
]
"""

ALL_EMU_LABELS = {
    "kitty": "Kitty (Kitty image protocol, cursor trail)",
    "ghostty": "Ghostty (Kitty image protocol, native UI)",
    "alacritty": "Alacritty (TOML config; Linux, macOS, Windows)",
    "wezterm": "WezTerm (Lua config, image protocol; Linux, macOS, Windows)",
    "foot": "Foot (Wayland terminal)",
    "termux": "Termux (Android colors, extra keys, font)",
}


def _default_emulator(os_name):
    if os_name == "windows":
        return "alacritty"
    if os_name == "android":
        return "termux"
    return "kitty"


def _emulators_for_os(os_name):
    if os_name == "android":
        return ["termux"]
    if os_name == "windows":
        return ["alacritty", "wezterm"]
    if os_name == "macos":
        return ["kitty", "ghostty", "alacritty", "wezterm"]
    return ["kitty", "ghostty", "alacritty", "wezterm", "foot"]


def get_options(ctx, current_opts=None):
    current_opts = current_opts or {}
    default_emu = _default_emulator(ctx.os)
    emu_choices = _emulators_for_os(ctx.os)
    emu_labels = {e: ALL_EMU_LABELS[e] for e in emu_choices}

    emu = current_opts.get("emulator", default_emu)
    if emu not in emu_choices:
        emu = default_emu

    opts = [
        {
            "key": "emulator",
            "label": "Terminal emulator",
            "help": "Pick which terminal to configure",
            "choices": emu_choices,
            "labels": emu_labels,
            "default": default_emu,
        },
    ]

    if emu == "termux":
        opts.extend([
            {
                "key": "extra_keys",
                "label": "Extra keys bar",
                "help": "Add a 2-row extra-keys bar (ESC, TAB, CTRL, ALT, arrows)",
                "choices": ["on", "off"],
                "labels": {"on": "on (write termux.properties)", "off": "off"},
                "default": "on",
            },
            {
                "key": "download_font",
                "label": "Install Nerd Font",
                "help": "Download the selected Nerd Font to ~/.termux/font.ttf",
                "choices": ["yes", "no"],
                "labels": {"yes": "yes", "no": "no"},
                "default": "yes",
            },
        ])
        return opts

    opts.extend([
        {
            "key": "theme",
            "label": "Color theme",
            "help": "Use the selected theme or pick a fixed override",
            "choices": ["global", "catppuccin-mocha", "none"],
            "labels": {
                "global": "global (match selected theme)",
                "catppuccin-mocha": "Catppuccin Mocha",
                "none": "none (skip theme colors)",
            },
            "default": "global",
        },
        {
            "key": "font_size",
            "label": "Font size",
            "help": "Uses the Nerd Font selected at the top",
            "choices": ["10", "11", "12", "13"],
            "labels": {"10": "10 pt", "11": "11 pt (default)", "12": "12 pt", "13": "13 pt"},
            "default": "11",
        },
        {
            "key": "download_font",
            "label": "Install missing Nerd Font",
            "help": "Download the selected Nerd Font into your user font folder if not installed",
            "choices": ["auto", "no"],
            "labels": {"auto": "auto (download if missing)", "no": "no (set font name only)"},
            "default": "auto",
        },
        {
            "key": "opacity",
            "label": "Background opacity",
            "help": "Window translucency (blur enabled where supported)",
            "choices": ["transparent", "subtle", "opaque"],
            "labels": {"transparent": "0.85 + blur", "subtle": "0.95 + blur", "opaque": "1.0 (solid)"},
            "default": "transparent",
        },
        {
            "key": "decorations",
            "label": "Window decorations",
            "help": "Standard OS titlebar and borders, or minimal chrome",
            "choices": ["native", "minimal"],
            "labels": {"native": "native (standard OS titlebar)", "minimal": "minimal (hide titlebar where supported)"},
            "default": "native",
        },
    ])

    if emu == "kitty":
        opts.append({
            "key": "cursor_trail",
            "label": "Cursor trail (Kitty)",
            "help": "Animated cursor trail effect",
            "choices": ["on", "off"],
            "labels": {"on": "on", "off": "off"},
            "default": "on",
        })

    return opts


OPTIONS = [
    {"key": "emulator", "label": "Terminal emulator", "choices": list(ALL_EMU_LABELS), "default": "kitty"},
    {"key": "theme", "label": "Color theme", "choices": ["global", "catppuccin-mocha", "none"], "default": "global"},
    {"key": "font_size", "label": "Font size", "choices": ["10", "11", "12", "13"], "default": "11"},
    {"key": "download_font", "label": "Install missing Nerd Font", "choices": ["auto", "no"], "default": "auto"},
    {"key": "opacity", "label": "Background opacity", "choices": ["transparent", "subtle", "opaque"], "default": "transparent"},
    {"key": "decorations", "label": "Window decorations", "choices": ["native", "minimal"], "default": "native"},
    {"key": "cursor_trail", "label": "Cursor trail", "choices": ["on", "off"], "default": "on"},
]


def _resolve_theme(ctx, theme_choice):
    if theme_choice == "catppuccin-mocha":
        return themes.get_theme("catppuccin-mocha")
    return getattr(ctx, "theme", None) or themes.get_theme()


def _install_kitty(ctx, options, active_font):
    theme_choice = options.get("theme", "global")
    font_size = options.get("font_size", "11")
    opacity = options.get("opacity", "transparent")
    cursor_trail = options.get("cursor_trail", "on")
    decorations = options.get("decorations", "native")

    src_dir = os.path.join(ctx.repo, ".config", "terminal", "kitty")
    dest_dir = os.path.join(ctx.config_dir, "kitty")

    with open(os.path.join(src_dir, "kitty.conf"), encoding="utf-8") as f:
        conf = f.read()

    op_val, blur_val = OPACITY_VALUES.get(opacity, ("0.85", "1"))
    conf = re.sub(r"(?m)^font_family\s+.*$", f"font_family      {active_font['name']}", conf)
    conf = re.sub(r"(?m)^font_size\s+.*$", f"font_size        {float(font_size):.1f}", conf)
    conf = re.sub(r"(?m)^background_opacity\s+.*$", f"background_opacity {op_val}", conf)
    conf = re.sub(r"(?m)^background_blur\s+.*$", f"background_blur {blur_val}", conf)
    if cursor_trail == "off":
        conf = re.sub(r"(?m)^cursor_trail\s+.*$", "cursor_trail 0", conf)

    hide = "titlebar-only" if decorations in ("minimal", "titlebar-only") else "no"
    platform_block = (
        f"macos_option_as_alt yes\nhide_window_decorations {hide}\n"
        if ctx.os == "macos"
        else f"linux_display_server auto\nhide_window_decorations {hide}\n"
    )
    conf = re.sub(
        r"(?ms)^linux_display_server\s+.*?^hide_window_decorations\s+[^\n]*\n?",
        platform_block,
        conf,
    )
    ctx.write_file(os.path.join(dest_dir, "kitty.conf"), conf, backup=True)

    theme_label = theme_choice
    if theme_choice != "none":
        active_theme = _resolve_theme(ctx, theme_choice)
        theme_label = active_theme["name"]
        ctx.write_file(os.path.join(dest_dir, "current-theme.conf"), themes.render_kitty_theme(active_theme), backup=True)

    ctx.log(f"terminal (kitty) ready (theme: {theme_label}, font: {active_font['name']} {font_size}pt).")


def _install_ghostty(ctx, options, active_font):
    theme_choice = options.get("theme", "global")
    font_size = options.get("font_size", "11")
    opacity = options.get("opacity", "transparent")
    decorations = options.get("decorations", "native")

    dest_dir = os.path.join(ctx.config_dir, "ghostty")
    op_val, blur_val = OPACITY_VALUES.get(opacity, ("0.85", "1"))

    lines = [
        f"font-family = {active_font['name']}",
        f"font-size = {font_size}",
        "",
        f"background-opacity = {op_val}",
        f"background-blur = {'true' if blur_val == '1' else 'false'}",
        f"window-decoration = {'false' if decorations == 'minimal' else 'true'}",
        "window-padding-x = 6",
        "window-padding-y = 6",
        "confirm-close-surface = false",
    ]
    if ctx.os == "macos":
        lines.append("macos-option-as-alt = true")

    theme_label = theme_choice
    if theme_choice != "none":
        active_theme = _resolve_theme(ctx, theme_choice)
        theme_label = active_theme["name"]
        lines.extend(["", themes.render_ghostty_colors(active_theme).rstrip()])

    ctx.write_file(os.path.join(dest_dir, "config"), "\n".join(lines) + "\n", backup=True)
    ctx.log(f"terminal (ghostty) ready (theme: {theme_label}, font: {active_font['name']} {font_size}pt).")


def _install_alacritty(ctx, options, active_font):
    theme_choice = options.get("theme", "global")
    font_size = options.get("font_size", "11")
    opacity = options.get("opacity", "transparent")
    decorations = options.get("decorations", "native")

    if ctx.os == "windows":
        appdata = os.environ.get("APPDATA") or os.path.join(ctx.home, "AppData", "Roaming")
        dest_dir = os.path.join(appdata, "alacritty")
    else:
        dest_dir = os.path.join(ctx.config_dir, "alacritty")

    op_val, blur_val = OPACITY_VALUES.get(opacity, ("0.85", "1"))
    dec_val = ("Buttonless" if ctx.os == "macos" else "None") if decorations == "minimal" else "Full"

    lines = []
    theme_label = theme_choice
    if theme_choice != "none":
        active_theme = _resolve_theme(ctx, theme_choice)
        theme_label = active_theme["name"]
        ctx.write_file(
            os.path.join(dest_dir, "raindrops-theme.toml"),
            themes.render_alacritty_colors(active_theme),
            backup=True,
        )
        lines.extend(["[general]", 'import = ["raindrops-theme.toml"]', ""])

    lines.extend([
        "[window]",
        f"opacity = {op_val}",
        f"blur = {'true' if blur_val == '1' else 'false'}",
        f'decorations = "{dec_val}"',
        "padding = { x = 6, y = 6 }",
        "dynamic_padding = true",
        "",
        "[font]",
        f"size = {float(font_size):.1f}",
        f'normal = {{ family = "{active_font["name"]}", style = "Regular" }}',
        f'bold = {{ family = "{active_font["name"]}", style = "Bold" }}',
        f'italic = {{ family = "{active_font["name"]}", style = "Italic" }}',
        "",
        "[cursor]",
        'style = { shape = "Block", blinking = "On" }',
        "blink_interval = 550",
        "",
        "[scrolling]",
        "history = 10000",
    ])
    if ctx.os == "windows" and shutil.which("pwsh"):
        lines.extend(["", "[terminal.shell]", 'program = "pwsh.exe"'])

    ctx.write_file(os.path.join(dest_dir, "alacritty.toml"), "\n".join(lines) + "\n", backup=True)
    ctx.log(f"terminal (alacritty) ready (theme: {theme_label}, font: {active_font['name']} {font_size}pt).")


def _install_wezterm(ctx, options, active_font):
    theme_choice = options.get("theme", "global")
    font_size = options.get("font_size", "11")
    opacity = options.get("opacity", "transparent")
    decorations = options.get("decorations", "native")

    dest_dir = os.path.join(ctx.config_dir, "wezterm")
    op_val, blur_val = OPACITY_VALUES.get(opacity, ("0.85", "1"))
    dec_val = "RESIZE" if decorations == "minimal" else "TITLE | RESIZE"

    lines = [
        'local wezterm = require("wezterm")',
        "local config = wezterm.config_builder()",
        "",
        f'config.font = wezterm.font("{active_font["name"]}")',
        f"config.font_size = {float(font_size):.1f}",
        f"config.window_background_opacity = {op_val}",
        f'config.window_decorations = "{dec_val}"',
        "config.window_padding = { left = 6, right = 6, top = 6, bottom = 6 }",
        "config.hide_tab_bar_if_only_one_tab = true",
        "config.enable_kitty_graphics = true",
    ]
    if ctx.os == "macos" and blur_val == "1":
        lines.append("config.macos_window_background_blur = 20")
    if ctx.os == "windows" and shutil.which("pwsh"):
        lines.append('config.default_prog = { "pwsh.exe" }')

    theme_label = theme_choice
    if theme_choice != "none":
        active_theme = _resolve_theme(ctx, theme_choice)
        theme_label = active_theme["name"]
        lines.extend(["", themes.render_wezterm_colors(active_theme).rstrip()])

    lines.extend(["", "return config", ""])
    ctx.write_file(os.path.join(dest_dir, "wezterm.lua"), "\n".join(lines), backup=True)
    ctx.log(f"terminal (wezterm) ready (theme: {theme_label}, font: {active_font['name']} {font_size}pt).")


def _install_foot(ctx, options, active_font):
    theme_choice = options.get("theme", "global")
    font_size = options.get("font_size", "11")
    opacity = options.get("opacity", "transparent")
    decorations = options.get("decorations", "native")

    dest_dir = os.path.join(ctx.config_dir, "foot")
    op_val, _ = OPACITY_VALUES.get(opacity, ("0.85", "1"))

    lines = [
        "[main]",
        f"font={active_font['name']}:size={font_size}",
        "pad=6x6",
        "",
        "[csd]",
        f"preferred={'none' if decorations == 'minimal' else 'server'}",
        "",
        "[scrollback]",
        "lines=10000",
        "",
        "[cursor]",
        "style=block",
        "blink=yes",
    ]

    theme_label = theme_choice
    if theme_choice != "none":
        active_theme = _resolve_theme(ctx, theme_choice)
        theme_label = active_theme["name"]
        color_block = themes.render_foot_colors(active_theme).rstrip().replace("[colors]\n", f"[colors]\nalpha={op_val}\n", 1)
        lines.extend(["", color_block])
    else:
        lines.extend(["", "[colors]", f"alpha={op_val}"])

    ctx.write_file(os.path.join(dest_dir, "foot.ini"), "\n".join(lines) + "\n", backup=True)
    ctx.log(f"terminal (foot) ready (theme: {theme_label}, font: {active_font['name']} {font_size}pt).")


def _install_termux(ctx, options, active_font):
    extra_keys = options.get("extra_keys", "on")
    download_font = options.get("download_font", "yes")
    active_theme = getattr(ctx, "theme", None) or themes.get_theme()

    termux_dir = os.path.join(ctx.home, ".termux")
    ctx.write_file(os.path.join(termux_dir, "colors.properties"), themes.render_termux_colors(active_theme), backup=True)
    if extra_keys == "on":
        ctx.write_file(os.path.join(termux_dir, "termux.properties"), TERMUX_PROPERTIES, backup=True)
    if download_font == "yes":
        fonts.install_font(ctx, active_font)

    if not ctx.dry_run and shutil.which("termux-reload-settings"):
        try:
            subprocess.run(["termux-reload-settings"], capture_output=True, timeout=5)
            ctx.log("  ✓ reloaded Termux settings")
        except (OSError, subprocess.SubprocessError):
            pass

    ctx.log(f"terminal (termux) ready (theme: {active_theme['name']}).")


def install(ctx, options=None):
    options = options or {}
    emu = options.get("emulator", _default_emulator(ctx.os))
    active_font = getattr(ctx, "font", None) or fonts.get_font()

    if emu == "termux":
        _install_termux(ctx, options, active_font)
        return

    if options.get("download_font", "auto") == "auto":
        if active_font["id"] not in fonts.detect_installed_fonts():
            fonts.install_font(ctx, active_font)

    handlers = {
        "kitty": _install_kitty,
        "ghostty": _install_ghostty,
        "alacritty": _install_alacritty,
        "wezterm": _install_wezterm,
        "foot": _install_foot,
    }
    handlers.get(emu, _install_kitty)(ctx, options, active_font)
