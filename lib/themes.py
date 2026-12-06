"""Color themes and per-tool theme renderers."""

THEMES = [
    {
        "id": "raindrops",
        "name": "Raindrops Blue",
        "description": "Dark navy with blue and cyan (default)",
        "screen_bg": "#0b1020",
        "panel_bg": "#141929",
        "border": "#769ff0",
        "accent": "#769ff0",
        "highlight": "#67e8f9",
        "secondary": "#a3aed2",
        "text": "#e3e5e5",
        "muted": "#8b95b7",
        "dim": "#565f89",
        "error": "#f7768b",
        "success": "#73daca",
        "warn": "#e0af68",
        "rain_top": (0x67, 0xE8, 0xF9),
        "rain_bot": (0x3B, 0x82, 0xF6),
        "ss_cap": "#a3aed2",
        "ss_cap_fg": "#090c0c",
        "ss_dir": "#769ff0",
        "ss_dir_fg": "#e3e5e5",
        "ss_git": "#394260",
        "ss_lang": "#212736",
        "ss_time": "#1d2230",
        "ss_fg": "#769ff0",
        "ss_err": "#f7768b",
        "kitty": {
            "fg": "#E3E5E5", "bg": "#141929",
            "sel_fg": "#141929", "sel_bg": "#769FF0",
            "cursor": "#67E8F9", "cursor_text": "#141929",
            "url": "#67E8F9",
            "active_border": "#769FF0", "inactive_border": "#394260", "bell_border": "#F7768B",
            "tab_active_fg": "#0B1020", "tab_active_bg": "#769FF0",
            "tab_inactive_fg": "#A3AED2", "tab_inactive_bg": "#1D2230", "tab_bar_bg": "#0B1020",
            "colors": [
                "#212736", "#F7768B", "#73DACA", "#E0AF68",
                "#769FF0", "#BB9AF7", "#67E8F9", "#A3AED2",
                "#565F89", "#FF8FA3", "#9ECE6A", "#F9E2AF",
                "#89B4FA", "#C0CAF5", "#7DCFFF", "#E3E5E5",
            ],
        },
    },
    {
        "id": "amethyst",
        "name": "Obsidian Violet",
        "description": "Black and purple (#a084fa)",
        "screen_bg": "#0b0b0d",
        "panel_bg": "#131317",
        "border": "#a084fa",
        "accent": "#a084fa",
        "highlight": "#b9a4fc",
        "secondary": "#b9a4fc",
        "text": "#f0f0f3",
        "muted": "#a0a0ac",
        "dim": "#747482",
        "error": "#e06c9f",
        "success": "#6ee7b7",
        "warn": "#e6d9a2",
        "rain_top": (0xB9, 0xA4, 0xFC),
        "rain_bot": (0x7C, 0x5C, 0xF5),
        "ss_cap": "#b9a4fc",
        "ss_cap_fg": "#0b0b0d",
        "ss_dir": "#a084fa",
        "ss_dir_fg": "#0b0b0d",
        "ss_git": "#252233",
        "ss_lang": "#1b1b22",
        "ss_time": "#131317",
        "ss_fg": "#b9a4fc",
        "ss_err": "#e06c9f",
        "kitty": {
            "fg": "#F0F0F3", "bg": "#0B0B0D",
            "sel_fg": "#0B0B0D", "sel_bg": "#A084FA",
            "cursor": "#B9A4FC", "cursor_text": "#0B0B0D",
            "url": "#A084FA",
            "active_border": "#A084FA", "inactive_border": "#202026", "bell_border": "#E06C9F",
            "tab_active_fg": "#0B0B0D", "tab_active_bg": "#A084FA",
            "tab_inactive_fg": "#A0A0AC", "tab_inactive_bg": "#131317", "tab_bar_bg": "#0B0B0D",
            "colors": [
                "#1B1B22", "#E06C9F", "#6EE7B7", "#E6D9A2",
                "#818CF8", "#A084FA", "#7DD3FC", "#D4D4DC",
                "#32323D", "#F472B6", "#86EFAC", "#F3E8B8",
                "#A5B4FC", "#B9A4FC", "#BAE6FD", "#F0F0F3",
            ],
        },
    },
    {
        "id": "catppuccin-mocha",
        "name": "Catppuccin Mocha",
        "description": "Catppuccin Mocha pastel",
        "screen_bg": "#11111b",
        "panel_bg": "#1e1e2e",
        "border": "#cba6f7",
        "accent": "#cba6f7",
        "highlight": "#94e2d5",
        "secondary": "#b4befe",
        "text": "#cdd6f4",
        "muted": "#a6adc8",
        "dim": "#6c7086",
        "error": "#f38ba8",
        "success": "#a6e3a1",
        "warn": "#f9e2af",
        "rain_top": (0xB4, 0xBE, 0xFE),
        "rain_bot": (0x89, 0xB4, 0xFA),
        "ss_cap": "#b4befe",
        "ss_cap_fg": "#11111b",
        "ss_dir": "#cba6f7",
        "ss_dir_fg": "#11111b",
        "ss_git": "#313244",
        "ss_lang": "#242438",
        "ss_time": "#181825",
        "ss_fg": "#cba6f7",
        "ss_err": "#f38ba8",
        "kitty": {
            "fg": "#CDD6F4", "bg": "#1E1E2E",
            "sel_fg": "#1E1E2E", "sel_bg": "#F5E0DC",
            "cursor": "#F5E0DC", "cursor_text": "#1E1E2E",
            "url": "#F5E0DC",
            "active_border": "#B4BEFE", "inactive_border": "#6C7086", "bell_border": "#F9E2AF",
            "tab_active_fg": "#11111B", "tab_active_bg": "#CBA6F7",
            "tab_inactive_fg": "#CDD6F4", "tab_inactive_bg": "#181825", "tab_bar_bg": "#11111B",
            "colors": [
                "#45475A", "#F38BA8", "#A6E3A1", "#F9E2AF",
                "#89B4FA", "#F5C2E7", "#94E2D5", "#BAC2DE",
                "#585B70", "#F38BA8", "#A6E3A1", "#F9E2AF",
                "#89B4FA", "#F5C2E7", "#94E2D5", "#A6ADC8",
            ],
        },
    },
    {
        "id": "emerald",
        "name": "Forest Mint",
        "description": "Dark green and mint",
        "screen_bg": "#091512",
        "panel_bg": "#0e1c18",
        "border": "#34d399",
        "accent": "#34d399",
        "highlight": "#5eead4",
        "secondary": "#a7f3d0",
        "text": "#ecfdf5",
        "muted": "#8ebaa8",
        "dim": "#476b5e",
        "error": "#e57373",
        "success": "#34d399",
        "warn": "#c8e68a",
        "rain_top": (0x6E, 0xE7, 0xB7),
        "rain_bot": (0x05, 0x96, 0x69),
        "ss_cap": "#a7f3d0",
        "ss_cap_fg": "#091512",
        "ss_dir": "#34d399",
        "ss_dir_fg": "#091512",
        "ss_git": "#1e4238",
        "ss_lang": "#142c26",
        "ss_time": "#0d1f1b",
        "ss_fg": "#6ee7b7",
        "ss_err": "#e57373",
        "kitty": {
            "fg": "#ECFDF5", "bg": "#0E1C18",
            "sel_fg": "#0E1C18", "sel_bg": "#6EE7B7",
            "cursor": "#5EEAD4", "cursor_text": "#0E1C18",
            "url": "#5EEAD4",
            "active_border": "#34D399", "inactive_border": "#1E4238", "bell_border": "#C8E68A",
            "tab_active_fg": "#091512", "tab_active_bg": "#34D399",
            "tab_inactive_fg": "#A7F3D0", "tab_inactive_bg": "#142C26", "tab_bar_bg": "#091512",
            "colors": [
                "#183029", "#E57373", "#34D399", "#C8E68A",
                "#4FC3F7", "#A78BFA", "#5EEAD4", "#B2DFDB",
                "#3A5E52", "#EF9A9A", "#6EE7B7", "#DCE775",
                "#81D4FA", "#C4B5FD", "#99F6E4", "#ECFDF5",
            ],
        },
    },
    {
        "id": "ocean",
        "name": "Deep Teal",
        "description": "Dark teal and cyan",
        "screen_bg": "#071318",
        "panel_bg": "#0b1a20",
        "border": "#22d3ee",
        "accent": "#22d3ee",
        "highlight": "#67e8f9",
        "secondary": "#99f6e4",
        "text": "#ecfeff",
        "muted": "#8bb8c2",
        "dim": "#436470",
        "error": "#ec6a88",
        "success": "#2dd4bf",
        "warn": "#d6d98b",
        "rain_top": (0x99, 0xF6, 0xE4),
        "rain_bot": (0x02, 0x84, 0xC7),
        "ss_cap": "#99f6e4",
        "ss_cap_fg": "#071318",
        "ss_dir": "#22d3ee",
        "ss_dir_fg": "#071318",
        "ss_git": "#163844",
        "ss_lang": "#0f2730",
        "ss_time": "#0a1b22",
        "ss_fg": "#67e8f9",
        "ss_err": "#ec6a88",
        "kitty": {
            "fg": "#ECFEFF", "bg": "#0B1A20",
            "sel_fg": "#0B1A20", "sel_bg": "#22D3EE",
            "cursor": "#67E8F9", "cursor_text": "#0B1A20",
            "url": "#2DD4BF",
            "active_border": "#22D3EE", "inactive_border": "#163844", "bell_border": "#D6D98B",
            "tab_active_fg": "#071318", "tab_active_bg": "#22D3EE",
            "tab_inactive_fg": "#99F6E4", "tab_inactive_bg": "#0F2730", "tab_bar_bg": "#071318",
            "colors": [
                "#142D36", "#EC6A88", "#2DD4BF", "#D6D98B",
                "#0EA5E9", "#818CF8", "#22D3EE", "#A5E4EE",
                "#355866", "#F48FB1", "#5EEAD4", "#E6EE9C",
                "#38BDF8", "#A5B4FC", "#67E8F9", "#ECFEFF",
            ],
        },
    },
    {
        "id": "indigo",
        "name": "Midnight Indigo",
        "description": "Dark indigo and periwinkle",
        "screen_bg": "#0c0e1e",
        "panel_bg": "#101326",
        "border": "#818cf8",
        "accent": "#818cf8",
        "highlight": "#a5b4fc",
        "secondary": "#c7d2fe",
        "text": "#eef2ff",
        "muted": "#9aa3c9",
        "dim": "#525a82",
        "error": "#e879a9",
        "success": "#67e8b5",
        "warn": "#d9c88e",
        "rain_top": (0xC7, 0xD2, 0xFE),
        "rain_bot": (0x4F, 0x46, 0xE5),
        "ss_cap": "#c7d2fe",
        "ss_cap_fg": "#0c0e1e",
        "ss_dir": "#818cf8",
        "ss_dir_fg": "#0c0e1e",
        "ss_git": "#292e54",
        "ss_lang": "#1c203d",
        "ss_time": "#13162b",
        "ss_fg": "#a5b4fc",
        "ss_err": "#e879a9",
        "kitty": {
            "fg": "#EEF2FF", "bg": "#101326",
            "sel_fg": "#101326", "sel_bg": "#818CF8",
            "cursor": "#A5B4FC", "cursor_text": "#101326",
            "url": "#818CF8",
            "active_border": "#818CF8", "inactive_border": "#292E54", "bell_border": "#D9C88E",
            "tab_active_fg": "#0C0E1E", "tab_active_bg": "#818CF8",
            "tab_inactive_fg": "#C7D2FE", "tab_inactive_bg": "#1C203D", "tab_bar_bg": "#0C0E1E",
            "colors": [
                "#1E2342", "#E879A9", "#67E8B5", "#D9C88E",
                "#6366F1", "#A78BFA", "#60A5FA", "#C7D2FE",
                "#49507A", "#F49AC2", "#99F6D0", "#EDE0B4",
                "#818CF8", "#C4B5FD", "#93C5FD", "#EEF2FF",
            ],
        },
    },
    {
        "id": "nord",
        "name": "Nordic Frost",
        "description": "Nord slate and frost blue",
        "screen_bg": "#1d222b",
        "panel_bg": "#2e3440",
        "border": "#88c0d0",
        "accent": "#88c0d0",
        "highlight": "#8fbcbb",
        "secondary": "#d8dee9",
        "text": "#eceff4",
        "muted": "#a5b1c2",
        "dim": "#616e88",
        "error": "#bf616a",
        "success": "#a3be8c",
        "warn": "#ebcb8b",
        "rain_top": (0x8F, 0xBC, 0xBB),
        "rain_bot": (0x5E, 0x81, 0xAC),
        "ss_cap": "#d8dee9",
        "ss_cap_fg": "#2e3440",
        "ss_dir": "#88c0d0",
        "ss_dir_fg": "#2e3440",
        "ss_git": "#434c5e",
        "ss_lang": "#3b4252",
        "ss_time": "#2e3440",
        "ss_fg": "#88c0d0",
        "ss_err": "#bf616a",
        "kitty": {
            "fg": "#ECEFF4", "bg": "#2E3440",
            "sel_fg": "#2E3440", "sel_bg": "#88C0D0",
            "cursor": "#88C0D0", "cursor_text": "#2E3440",
            "url": "#8FBCBB",
            "active_border": "#88C0D0", "inactive_border": "#4C566A", "bell_border": "#EBCB8B",
            "tab_active_fg": "#2E3440", "tab_active_bg": "#88C0D0",
            "tab_inactive_fg": "#D8DEE9", "tab_inactive_bg": "#3B4252", "tab_bar_bg": "#1D222B",
            "colors": [
                "#3B4252", "#BF616A", "#A3BE8C", "#EBCB8B",
                "#81A1C1", "#B48EAD", "#88C0D0", "#E5E9F0",
                "#4C566A", "#BF616A", "#A3BE8C", "#EBCB8B",
                "#81A1C1", "#B48EAD", "#8FBCBB", "#ECEFF4",
            ],
        },
    },
]

THEME_MAP = {t["id"]: t for t in THEMES}
DEFAULT_THEME_ID = "raindrops"


def get_theme(theme_id=None):
    return THEME_MAP.get(theme_id or DEFAULT_THEME_ID, THEMES[0])


def hex_to_rgb(hex_str):
    h = hex_str.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _bare(hex_str):
    return hex_str.lstrip("#").lower()


def render_kitty_theme(theme):
    k = theme["kitty"]
    lines = [
        "# vim:ft=kitty",
        f"## name: {theme['name']}",
        "",
        f"foreground              {k['fg']}",
        f"background              {k['bg']}",
        f"selection_foreground    {k['sel_fg']}",
        f"selection_background    {k['sel_bg']}",
        "",
        f"cursor                  {k['cursor']}",
        f"cursor_text_color       {k['cursor_text']}",
        f"url_color               {k['url']}",
        "",
        f"active_border_color     {k['active_border']}",
        f"inactive_border_color   {k['inactive_border']}",
        f"bell_border_color       {k['bell_border']}",
        "",
        f"wayland_titlebar_color  {k['bg']}",
        f"macos_titlebar_color    {k['bg']}",
        "",
        f"active_tab_foreground   {k['tab_active_fg']}",
        f"active_tab_background   {k['tab_active_bg']}",
        f"inactive_tab_foreground {k['tab_inactive_fg']}",
        f"inactive_tab_background {k['tab_inactive_bg']}",
        f"tab_bar_background      {k['tab_bar_bg']}",
        "",
    ]
    for i, c in enumerate(k["colors"]):
        lines.append(f"color{i:<2} {c}")
    return "\n".join(lines) + "\n"


def render_fish_theme(theme):
    c = theme["kitty"]["colors"]
    return (
        f"# Fish syntax colors ({theme['name']})\n"
        "if status is-interactive\n"
        f"    set -g fish_color_normal {_bare(theme['text'])}\n"
        f"    set -g fish_color_command {_bare(theme['accent'])}\n"
        f"    set -g fish_color_keyword {_bare(c[5])}\n"
        f"    set -g fish_color_quote {_bare(c[2])}\n"
        f"    set -g fish_color_redirection {_bare(theme['highlight'])}\n"
        f"    set -g fish_color_end {_bare(theme['secondary'])}\n"
        f"    set -g fish_color_error {_bare(theme['error'])}\n"
        f"    set -g fish_color_param {_bare(theme['text'])}\n"
        f"    set -g fish_color_option {_bare(theme['secondary'])}\n"
        f"    set -g fish_color_comment {_bare(theme['dim'])}\n"
        f"    set -g fish_color_selection --background={_bare(theme['ss_git'])}\n"
        f"    set -g fish_color_search_match --background={_bare(theme['ss_git'])}\n"
        f"    set -g fish_color_operator {_bare(theme['highlight'])}\n"
        f"    set -g fish_color_escape {_bare(c[5])}\n"
        f"    set -g fish_color_autosuggestion {_bare(theme['dim'])}\n"
        f"    set -g fish_pager_color_progress {_bare(theme['muted'])}\n"
        f"    set -g fish_pager_color_prefix {_bare(theme['accent'])} --bold\n"
        f"    set -g fish_pager_color_completion {_bare(theme['text'])}\n"
        f"    set -g fish_pager_color_description {_bare(theme['muted'])}\n"
        f"    set -g fish_pager_color_selected_background --background={_bare(theme['ss_git'])}\n"
        "end\n"
    )


def render_btop_theme(theme):
    k = theme["kitty"]
    c = k["colors"]
    return (
        f"# btop theme ({theme['name']})\n"
        f'theme[main_bg]="{k["bg"]}"\n'
        f'theme[main_fg]="{k["fg"]}"\n'
        f'theme[title]="{theme["text"]}"\n'
        f'theme[hi_fg]="{theme["highlight"]}"\n'
        f'theme[selected_bg]="{theme["ss_git"]}"\n'
        f'theme[selected_fg]="{theme["highlight"]}"\n'
        f'theme[inactive_fg]="{theme["dim"]}"\n'
        f'theme[graph_text]="{theme["muted"]}"\n'
        f'theme[meter_bg]="{theme["ss_lang"]}"\n'
        f'theme[proc_misc]="{theme["secondary"]}"\n'
        f'theme[cpu_box]="{theme["accent"]}"\n'
        f'theme[mem_box]="{c[2]}"\n'
        f'theme[net_box]="{c[5]}"\n'
        f'theme[proc_box]="{theme["secondary"]}"\n'
        f'theme[div_line]="{theme["dim"]}"\n'
        f'theme[temp_start]="{c[2]}"\n'
        f'theme[temp_mid]="{theme["warn"]}"\n'
        f'theme[temp_end]="{theme["error"]}"\n'
        f'theme[cpu_start]="{theme["highlight"]}"\n'
        f'theme[cpu_mid]="{theme["accent"]}"\n'
        f'theme[cpu_end]="{c[5]}"\n'
        f'theme[free_start]="{c[2]}"\n'
        f'theme[free_mid]="{theme["highlight"]}"\n'
        f'theme[free_end]="{theme["accent"]}"\n'
        f'theme[cached_start]="{theme["accent"]}"\n'
        f'theme[cached_mid]="{c[5]}"\n'
        f'theme[cached_end]="{theme["secondary"]}"\n'
        f'theme[available_start]="{theme["highlight"]}"\n'
        f'theme[available_mid]="{c[2]}"\n'
        f'theme[available_end]="{theme["accent"]}"\n'
        f'theme[used_start]="{theme["accent"]}"\n'
        f'theme[used_mid]="{c[5]}"\n'
        f'theme[used_end]="{theme["error"]}"\n'
        f'theme[download_start]="{theme["highlight"]}"\n'
        f'theme[download_mid]="{theme["accent"]}"\n'
        f'theme[download_end]="{c[5]}"\n'
        f'theme[upload_start]="{c[2]}"\n'
        f'theme[upload_mid]="{theme["secondary"]}"\n'
        f'theme[upload_end]="{theme["error"]}"\n'
        f'theme[process_start]="{theme["highlight"]}"\n'
        f'theme[process_mid]="{theme["accent"]}"\n'
        f'theme[process_end]="{theme["error"]}"\n'
    )


def render_termux_colors(theme):
    k = theme["kitty"]
    lines = [
        f"# Termux colors ({theme['name']})",
        f"background={k['bg']}",
        f"foreground={k['fg']}",
        f"cursor={k['cursor']}",
    ]
    for i, color in enumerate(k["colors"]):
        lines.append(f"color{i}={color}")
    return "\n".join(lines) + "\n"


def render_powershell_colors(theme):
    c = theme["kitty"]["colors"]
    return (
        f"# PSReadLine colors ({theme['name']})\n"
        "if (Get-Module -ListAvailable -Name PSReadLine) {\n"
        "    Set-PSReadLineOption -Colors @{\n"
        f"        Command            = '{theme['accent']}'\n"
        f"        Parameter          = '{theme['secondary']}'\n"
        f"        String             = '{c[2]}'\n"
        f"        Operator           = '{theme['highlight']}'\n"
        f"        Variable           = '{c[5]}'\n"
        f"        Number             = '{theme['warn']}'\n"
        f"        Type               = '{theme['highlight']}'\n"
        f"        Comment            = '{theme['dim']}'\n"
        f"        Keyword            = '{c[5]}'\n"
        f"        Error              = '{theme['error']}'\n"
        f"        InlinePrediction   = '{theme['dim']}'\n"
        "    }\n"
        "}\n"
    )


def render_alacritty_colors(theme):
    k = theme["kitty"]
    c = k["colors"]
    return (
        f"# Alacritty colors ({theme['name']})\n"
        "[colors.primary]\n"
        f'background = "{k["bg"]}"\n'
        f'foreground = "{k["fg"]}"\n'
        "\n"
        "[colors.cursor]\n"
        f'text = "{k["cursor_text"]}"\n'
        f'cursor = "{k["cursor"]}"\n'
        "\n"
        "[colors.selection]\n"
        f'text = "{k["sel_fg"]}"\n'
        f'background = "{k["sel_bg"]}"\n'
        "\n"
        "[colors.normal]\n"
        f'black   = "{c[0]}"\n'
        f'red     = "{c[1]}"\n'
        f'green   = "{c[2]}"\n'
        f'yellow  = "{c[3]}"\n'
        f'blue    = "{c[4]}"\n'
        f'magenta = "{c[5]}"\n'
        f'cyan    = "{c[6]}"\n'
        f'white   = "{c[7]}"\n'
        "\n"
        "[colors.bright]\n"
        f'black   = "{c[8]}"\n'
        f'red     = "{c[9]}"\n'
        f'green   = "{c[10]}"\n'
        f'yellow  = "{c[11]}"\n'
        f'blue    = "{c[12]}"\n'
        f'magenta = "{c[13]}"\n'
        f'cyan    = "{c[14]}"\n'
        f'white   = "{c[15]}"\n'
    )


def render_ghostty_colors(theme):
    k = theme["kitty"]
    c = k["colors"]
    lines = [
        f"# Ghostty colors ({theme['name']})",
        f"background = {k['bg']}",
        f"foreground = {k['fg']}",
        f"cursor-color = {k['cursor']}",
        f"cursor-text = {k['cursor_text']}",
        f"selection-background = {k['sel_bg']}",
        f"selection-foreground = {k['sel_fg']}",
    ]
    for i, col in enumerate(c):
        lines.append(f"palette = {i}={col}")
    return "\n".join(lines) + "\n"


def render_foot_colors(theme):
    k = theme["kitty"]
    c = k["colors"]
    lines = [
        f"# Foot colors ({theme['name']})",
        "[colors]",
        f"background={_bare(k['bg'])}",
        f"foreground={_bare(k['fg'])}",
        f"selection-background={_bare(k['sel_bg'])}",
        f"selection-foreground={_bare(k['sel_fg'])}",
    ]
    for i in range(8):
        lines.append(f"regular{i}={_bare(c[i])}")
    for i in range(8):
        lines.append(f"bright{i}={_bare(c[i + 8])}")
    return "\n".join(lines) + "\n"


def render_wezterm_colors(theme):
    k = theme["kitty"]
    c = k["colors"]
    ansi = ", ".join(f'"{x}"' for x in c[:8])
    brights = ", ".join(f'"{x}"' for x in c[8:16])
    return (
        f"-- WezTerm colors ({theme['name']})\n"
        "config.colors = {\n"
        f'  foreground = "{k["fg"]}",\n'
        f'  background = "{k["bg"]}",\n'
        f'  cursor_bg = "{k["cursor"]}",\n'
        f'  cursor_fg = "{k["cursor_text"]}",\n'
        f'  cursor_border = "{k["cursor"]}",\n'
        f'  selection_fg = "{k["sel_fg"]}",\n'
        f'  selection_bg = "{k["sel_bg"]}",\n'
        f"  ansi = {{ {ansi} }},\n"
        f"  brights = {{ {brights} }},\n"
        "}\n"
    )
