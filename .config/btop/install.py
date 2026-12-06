"""btop installer."""
import os

from lib import themes

NAME = "btop"
DESCRIPTION = "btop config + theme"
PLATFORMS = {"linux", "macos", "android"}

OPTIONS = [
    {
        "key": "background",
        "label": "Background fill",
        "help": "Transparent lets your terminal opacity show through",
        "choices": ["transparent", "solid"],
        "labels": {
            "transparent": "transparent (inherit terminal background)",
            "solid": "solid (use theme background color)",
        },
        "default": "transparent",
    },
    {
        "key": "graph_symbol",
        "label": "Graph symbol",
        "help": "Character set used for CPU, memory, and network graphs",
        "choices": ["braille", "block", "tty"],
        "labels": {
            "braille": "braille (default)",
            "block": "block",
            "tty": "tty (ASCII-safe)",
        },
        "default": "braille",
    },
    {
        "key": "vim_keys",
        "label": "Vim keybindings",
        "help": "Use h/j/k/l for navigation inside btop",
        "choices": ["off", "on"],
        "labels": {"off": "off (arrow keys)", "on": "on (h/j/k/l)"},
        "default": "off",
    },
]


def _render_btop_conf(theme_path, background, graph_symbol, vim_keys):
    theme_bg = "True" if background == "solid" else "False"
    vim = "True" if vim_keys == "on" else "False"
    return (
        f'color_theme = "{theme_path}"\n'
        f"theme_background = {theme_bg}\n"
        "truecolor = True\n"
        "force_tty = False\n"
        "rounded_corners = True\n"
        f'graph_symbol = "{graph_symbol}"\n'
        'shown_boxes = "cpu mem net proc"\n'
        "update_ms = 1000\n"
        'proc_sorting = "cpu lazy"\n'
        "proc_tree = False\n"
        "proc_colors = True\n"
        "proc_gradient = True\n"
        "proc_per_core = False\n"
        f"vim_keys = {vim}\n"
        'clock_format = "%H:%M"\n'
        "show_battery = True\n"
        "show_disks = True\n"
        "only_physical = True\n"
        "mem_graphs = True\n"
        "net_auto = True\n"
    )


def install(ctx, options=None):
    options = options or {}
    background = options.get("background", "transparent")
    graph_symbol = options.get("graph_symbol", "braille")
    vim_keys = options.get("vim_keys", "off")
    active_theme = getattr(ctx, "theme", None) or themes.get_theme()

    dest_dir = os.path.join(ctx.config_dir, "btop")
    theme_file = os.path.join(dest_dir, "themes", "raindrops.theme")

    ctx.write_file(theme_file, themes.render_btop_theme(active_theme), backup=True)
    ctx.write_file(
        os.path.join(dest_dir, "btop.conf"),
        _render_btop_conf(theme_file, background, graph_symbol, vim_keys),
        backup=True,
    )
    ctx.log(f"btop ready (theme: {active_theme['name']}, bg: {background}, graphs: {graph_symbol}).")
