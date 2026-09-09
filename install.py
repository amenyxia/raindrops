#!/usr/bin/env python3
"""raindrops installer runtime.

Discovers per-tool installers at .config/<tool>/install.py (next to each
tool's dotfiles) and runs the chosen one's install(ctx). Adding a new
dotfile tool = add .config/<tool>/install.py (NAME/DESCRIPTION/install).
This runtime needs no changes.

TUI: if Textual is importable and stdin is a TTY, drives a polished Textual
app (root tool picker + per-tool option screens). Otherwise it falls back
to the no-dependency prompters in tuitui.py (non-interactive / no Textual).

Launched by the install.sh bootstrap, which clones the repo to a temp
folder and runs this file from the clone.
"""
import importlib.util
import os
import sys

import tuitui

# ---------- OS detection ----------
def detect_os():
    p = sys.platform
    if p == "darwin":
        return "macos"
    prefix = os.environ.get("PREFIX")
    if prefix and os.path.isdir(os.path.join(prefix, "bin")):
        return "android"
    if p.startswith("win") or os.environ.get("OS") == "Windows_NT":
        return "windows"
    try:
        with open("/etc/os-release") as f:
            if "cachyos" in f.read().lower():
                return "cachyos"
    except OSError:
        pass
    return "linux"


# ---------- repo path ----------
REPO = os.path.dirname(os.path.abspath(__file__))
if REPO not in sys.path:
    sys.path.insert(0, REPO)


class Ctx:
    """Shared context passed to each tool installer's install(ctx)."""

    def __init__(self):
        self.repo = REPO
        self.os = detect_os()
        self.home = os.path.expanduser("~")


# ---------- discover .config/<tool>/install.py ----------
def discover_tools(repo):
    tools = []
    cfg_root = os.path.join(repo, ".config")
    if not os.path.isdir(cfg_root):
        return tools
    for name in sorted(os.listdir(cfg_root)):
        inst = os.path.join(cfg_root, name, "install.py")
        if not os.path.isfile(inst):
            continue
        mod_name = f"raindrops_tool_{name}"
        spec = importlib.util.spec_from_file_location(mod_name, inst)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
        if hasattr(mod, "install") and hasattr(mod, "NAME"):
            tools.append(mod)
    return tools


# ---------- fallback: no-dependency prompters ----------
def run_prompters(ctx, tools):
    print()
    print("raindrops · pick a config to install")
    for i, mod in enumerate(tools, 1):
        print(f"  {i}) {mod.NAME} — {getattr(mod, 'DESCRIPTION', '')}")
    all_i = len(tools) + 1
    print(f"  {all_i}) all")
    n = tuitui.ask(f"choose [1-{all_i}] (0 to cancel): ", all_i)
    if n == "0":
        print("cancelled")
        return
    i = int(n) if n.isdigit() and 1 <= int(n) <= all_i else all_i
    if i == all_i:
        for mod in tools:
            opts = mod.collect_options(ctx) if hasattr(mod, "collect_options") else {}
            mod.install(ctx, opts)
    else:
        mod = tools[i - 1]
        opts = mod.collect_options(ctx) if hasattr(mod, "collect_options") else {}
        mod.install(ctx, opts)
    print("\ndone. Open a new shell to apply.")


# ---------- Textual: polished TUI ----------
def have_textual():
    try:
        import textual  # noqa: F401
        return True
    except ImportError:
        return False


def _is_tty():
    try:
        return sys.stdin.isatty()
    except (AttributeError, ValueError):
        return False


def _default_options(mod):
    """Default options dict for a tool, seeded from its OPTIONS model."""
    opts = {}
    for group in getattr(mod, "OPTIONS", []):
        opts[group["key"]] = group.get("default")
    return opts


try:
    from textual.app import App
    from textual.containers import Vertical
    from textual.screen import Screen
    from textual.widgets import Label, Static
    from textual.widget import Widget
    _HAVE_TEXTUAL = True
except ImportError:
    _HAVE_TEXTUAL = False

if _HAVE_TEXTUAL:

    class RaindropsApp(App):
        TITLE = "raindrops"
        CSS = """
        Screen {
            layers: background default;
            layout: vertical;
            align: center middle;
            overflow-y: auto;
            background: #0b1020;
        }
        RainBackground {
            layer: background;
            position: absolute;
            width: 100%;
            height: 100%;
        }
        #panel {
            width: 84;
            height: auto;
            margin: 0 2;
            border: round $primary;
            background: $surface;
            padding: 1 2;
        }
        .header {
            text-style: bold;
            color: $primary;
            margin-bottom: 1;
        }
        #menu {
            color: $text;
        }
        #hintbar {
            width: 84;
            margin: 1 2 0 2;
            color: $text;
            text-style: italic;
        }
        """

        def __init__(self, ctx, tools):
            super().__init__()
            self.ctx = ctx
            self.tools = tools
            self.view = "tools"
            self.cursor = 0
            self._return_cursor = 0
            self.selected = set()
            self.opts = {mod.NAME: _default_options(mod) for mod in tools}
            self._header = None
            self._menu = None

        def compose(self):
            yield RainBackground()
            yield Vertical(
                Label("[bold]raindrops · pick configs to install (multi-select)[/]",
                      classes="header"),
                Static("", id="menu"),
                id="panel",
            )
            yield Label("↑↓ move   Enter select   → descend   ← ascend   Esc cancel",
                        id="hintbar")

        def build_screens(self):
            return Screen(id="raindrops", title="raindrops")

        def on_mount(self):
            self._header = self.query_one("Label.header")
            self._menu = self.query_one("#menu")
            self._apply_layout()
            self._render()

        def on_resize(self, event):
            self._apply_layout()
            self._render()

        def _apply_layout(self):
            """Responsive: shrink the panel on narrow/mobile terminals."""
            panel = self.query_one("#panel")
            hint = self.query_one("#hintbar")
            tw = self.size.width
            if tw >= 90:
                panel.styles.width = 84
                panel.styles.padding = (1, 2)
                hint.styles.width = 84
            else:
                narrow = max(tw - 4, 40)
                panel.styles.width = narrow
                panel.styles.padding = (0, 1)
                hint.styles.width = narrow

        def _inner_width(self):
            p = self.query_one("#panel")
            padx = p.styles.padding.left + p.styles.padding.right
            return max(p.size.width - 2 * padx - 2, 10)

        # ---- row model ----
        def _tool_rows(self):
            rows = [("tool", i) for i in range(len(self.tools))]
            rows.append(("install", None))
            return rows

        def _config_rows(self, mod):
            rows = []
            for group in getattr(mod, "OPTIONS", []):
                rows.append(("header", group))
                if group.get("help"):
                    rows.append(("help", group))
                for choice in group["choices"]:
                    rows.append(("choice", group, choice))
            return rows

        def _current_rows(self):
            if self.view == "tools":
                return self._tool_rows()
            mod = next((m for m in self.tools if m.NAME == self.view), None)
            return self._config_rows(mod) if mod else []

        def _render(self):
            if self._menu is None:
                return
            rows = self._current_rows()
            if self.cursor >= len(rows):
                self.cursor = max(len(rows) - 1, 0)
            lines = []
            if self.view == "tools":
                for i, row in enumerate(rows):
                    prefix = "» " if i == self.cursor else "  "
                    if row[0] == "tool":
                        mod = self.tools[row[1]]
                        mark = "✓" if mod.NAME in self.selected else " "
                        lines.append(f"{prefix}[{mark}] {mod.NAME}")
                    else:
                        n = len(self.selected)
                        lines.append(f"{prefix}Install ({n} selected)")
            else:
                opts = self.opts.get(self.view, {})
                for i, row in enumerate(rows):
                    prefix = "» " if i == self.cursor else "  "
                    if row[0] == "header":
                        lines.append(prefix + row[1]["label"].upper())
                    elif row[0] == "help":
                        help_text = row[1].get("help", "")
                        maxw = self._inner_width() - 3
                        if len(help_text) > maxw:
                            help_text = help_text[:maxw - 1] + "…"
                        lines.append("   " + help_text)
                    else:
                        group, choice = row[1], row[2]
                        cur = opts.get(group["key"])
                        if group.get("multi"):
                            cur_list = cur if isinstance(cur, list) else []
                            dot = "●" if choice in cur_list else " "
                        else:
                            dot = "●" if cur == choice else " "
                        label = group.get("labels", {}).get(choice, choice)
                        lines.append(f"{prefix} {dot} {label}")
            self._menu.update("\n".join(lines))
            if self.view == "tools":
                self._header.content = "[bold]raindrops · pick configs to install (multi-select)[/]"
            else:
                self._header.content = f"[bold]{self.view} · options[/]"

        def _move(self, delta):
            rows = self._current_rows()
            n = len(rows)
            if n:
                idx = (self.cursor + delta) % n
                # Skip non-selectable help/tooltip rows so the cursor lands
                # only on headers and choices.
                while rows[idx][0] == "help":
                    idx = (idx + delta) % n
                self.cursor = idx
                self._render()
                self._keep_cursor_visible()

        def _keep_cursor_visible(self):
            """Arrow-key-driven scroll: keep the highlighted row in the
            MIDDLE of the visible window (like vim/less). Centers the view
            on the cursor on every move."""
            if self._menu is None:
                return
            screen = self.app.screen
            panel = self.query_one("#panel")
            pad_top = 0 if self.size.width < 90 else 1
            # Content-coord top of the first menu row:
            # panel content top + 1 (border) + pad_top + 1 (header line)
            panel_content_top = panel.region.y + screen.scroll_offset.y
            first_menu_line = panel_content_top + 1 + pad_top + 1
            cursor_line = first_menu_line + self.cursor
            view_h = screen.size.height
            center = view_h // 2
            max_scroll = max(0, screen.virtual_size.height - view_h)
            target = max(0, min(cursor_line - center, max_scroll))
            screen.scroll_to(y=target, immediate=True)

        def on_key(self, event):
            k = event.key
            rows = self._current_rows()
            row = rows[self.cursor] if rows and self.cursor < len(rows) else None
            if self.view == "tools":
                if k == "up":
                    self._move(-1)
                elif k == "down":
                    self._move(1)
                elif k in ("enter", "space"):
                    if row and row[0] == "tool":
                        mod = self.tools[row[1]]
                        if mod.NAME in self.selected:
                            self.selected.discard(mod.NAME)
                        else:
                            self.selected.add(mod.NAME)
                        self._render()
                    elif row and row[0] == "install" and self.selected:
                        for name in sorted(self.selected):
                            mod = next((m for m in self.tools if m.NAME == name), None)
                            if mod:
                                mod.install(self.ctx, self.opts.get(name))
                        self.notify(f"installed {len(self.selected)} config(s)")
                        self.exit()
                elif k == "right":
                    if row and row[0] == "tool":
                        mod = self.tools[row[1]]
                        self._return_cursor = row[1]
                        self.view = mod.NAME
                        self.cursor = 0
                        self._render()
                elif k == "escape":
                    self.exit()
            else:
                if k == "up":
                    self._move(-1)
                elif k == "down":
                    self._move(1)
                elif k in ("enter", "right"):
                    if row and row[0] == "choice":
                        group, choice = row[1], row[2]
                        opts = self.opts[self.view]
                        key = group["key"]
                        if group.get("multi"):
                            cur = opts.get(key)
                            if not isinstance(cur, list):
                                cur = []
                            if choice in cur:
                                cur.remove(choice)
                            else:
                                cur.append(choice)
                            opts[key] = cur
                        else:
                            opts[key] = choice
                        self._render()
                elif k == "left":
                    self.view = "tools"
                    self.cursor = self._return_cursor
                    self._render()
                elif k == "escape":
                    self.exit()


class RainBackground(Widget):
    """Animated rain background: cyan→blue gradient drops falling behind the panel."""

    def __init__(self):
        super().__init__()
        self._drops = []
        self._timer = None

    def on_mount(self):
        self._sync_width()
        self._init_drops()
        self._timer = self.set_interval(0.05, self._tick)

    def _sync_width(self):
        # Span the FULL terminal width (not just the content region, which
        # shrinks when a vertical scrollbar appears) so rain falls across
        # the whole screen, including behind the scrollbar column.
        self.styles.width = self.app.size.width

    def _init_drops(self):
        import random
        w = self.size.width or 80
        h = self.size.height or 24
        # Spread drops evenly across the FULL width so no region (e.g. the
        # space beside the panel) is left without rain.
        count = max(12, w // 2)
        step = max(1, w // count)
        self._drops = [
            {"x": (i * step + random.randint(0, step - 1)) % w,
             "y": float(random.randrange(h)),
             "v": random.uniform(0.2, 0.6)}
            for i in range(count)
        ]

    def _tick(self):
        w = self.size.width or 80
        h = self.size.height or 24
        # Pin the rain to the terminal's TOP edge (its start location), not
        # the scrolling content origin: offset the rain's y by the screen's
        # scroll offset so it stays put while the panel content scrolls.
        screen = self.app.screen
        self.offset = (0, screen.scroll_offset.y)
        for d in self._drops:
            d["y"] += d["v"]
            if d["y"] >= h:
                d["y"] = 0.0
                # Keep x fixed: each drop falls in a straight vertical line
                # (no sudden x-jumps), so the rain looks calm, not jagged.
        self.refresh()

    def on_resize(self, event):
        self._sync_width()
        self._init_drops()
        self.refresh()

    def render(self):
        from rich.color import Color
        from rich.style import Style
        from rich.text import Text
        w = self.size.width or 80
        h = self.size.height or 24
        pos = {}
        for d in self._drops:
            pos[(d["x"] % w, int(d["y"]) % h)] = d
        text = Text()
        for y in range(h):
            line = Text()
            for x in range(w):
                d = pos.get((x, y))
                if d is not None:
                    t = y / max(h - 1, 1)
                    r = int(0x67 + (0x3b - 0x67) * t)
                    g = int(0xe8 + (0x82 - 0xe8) * t)
                    b = int(0xf9 + (0xf6 - 0xf9) * t)
                    fg = Color.from_rgb(r, g, b)
                    line.append("|", style=Style(color=fg))
                else:
                    line.append(" ")
            if y:
                text.append("\n")
            text.append(line)
        return text


def run_textual(ctx, tools):
    RaindropsApp(ctx, tools).run()
    print("\ndone. Open a new shell to apply.")


def main():
    ctx = Ctx()
    tools = discover_tools(ctx.repo)
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "all":
        # Auto-install every tool with default options (no TUI, no prompts).
        for mod in tools:
            mod.install(ctx)
        print("\ndone. Open a new shell to apply.")
        return
    if arg is not None:
        # A tool name as the arg auto-installs just that tool with defaults.
        match = next((m for m in tools if m.NAME == arg), None)
        if match is not None:
            match.install(ctx)
            print("\ndone. Open a new shell to apply.")
            return
    if have_textual() and _is_tty():
        run_textual(ctx, tools)
    else:
        run_prompters(ctx, tools)


if __name__ == "__main__":
    main()
