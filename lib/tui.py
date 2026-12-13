"""Textual TUI for raindrops (rain background, theme/font pickers, live install logs)."""
import random
import subprocess
import sys
import textwrap
import threading

from lib import context, fonts, packages, themes

try:
    from rich.color import Color
    from rich.style import Style
    from rich.text import Text
    from textual.app import App
    from textual.containers import Vertical
    from textual.widget import Widget
    from textual.widgets import Label, Static

    HAVE_TEXTUAL = True
except ImportError:
    HAVE_TEXTUAL = False

SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


def is_tty():
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except (AttributeError, ValueError):
        return False


if HAVE_TEXTUAL:

    class RainBackground(Widget):
        """Animated 3-layer rain background with precomputed row styles."""

        LAYERS = (
            ("╵", 0.16, 0.30, 0.45),
            ("┆", 0.30, 0.48, 0.72),
            ("│", 0.48, 0.72, 1.00),
        )

        def __init__(self):
            super().__init__()
            self._drops = []
            self._style_lut = []
            self._timer = None

        def on_mount(self):
            self._sync_width()
            self._init_drops()
            self._timer = self.set_interval(0.06, self._tick)

        def _sync_width(self):
            self.styles.width = self.app.size.width

        def _build_style_lut(self, h):
            bg_r, bg_g, bg_b = 0x0B, 0x10, 0x20
            top_r, top_g, top_b = 0x67, 0xE8, 0xF9
            bot_r, bot_g, bot_b = 0x3B, 0x82, 0xF6
            lut = []
            for y in range(h):
                t = y / max(h - 1, 1)
                base_r = top_r + (bot_r - top_r) * t
                base_g = top_g + (bot_g - top_g) * t
                base_b = top_b + (bot_b - top_b) * t
                row_styles = {}
                for _, _, _, a in self.LAYERS:
                    r = int(bg_r + (base_r - bg_r) * a)
                    g = int(bg_g + (base_g - bg_g) * a)
                    b = int(bg_b + (base_b - bg_b) * a)
                    row_styles[a] = Style(color=Color.from_rgb(r, g, b))
                lut.append(row_styles)
            self._style_lut = lut

        def _init_drops(self):
            w = self.size.width or self.app.size.width or 80
            h = self.size.height or self.app.size.height or 24
            self._build_style_lut(h)
            count = max(20, int(w * 0.6))
            self._drops = [
                {
                    "x": min(w - 1, int((i + random.random()) * w / count)),
                    "y": float(random.randrange(h)),
                    "v": random.uniform(vmin, vmax),
                    "ch": glyph,
                    "a": intensity,
                }
                for i in range(count)
                for glyph, vmin, vmax, intensity in (random.choice(self.LAYERS),)
            ]

        def _tick(self):
            h = self.size.height or 24
            self.offset = (0, self.app.screen.scroll_offset.y)
            for d in self._drops:
                d["y"] += d["v"]
                if d["y"] >= h:
                    d["y"] = 0.0
            self.refresh()

        def on_resize(self, event):
            self._sync_width()
            self._init_drops()
            self.refresh()

        def render(self):
            w = self.size.width or 80
            h = self.size.height or 24
            if len(self._style_lut) != h:
                self._build_style_lut(h)

            by_row = {}
            for d in self._drops:
                y = int(d["y"]) % h
                x = d["x"] % w
                row = by_row.setdefault(y, {})
                prev = row.get(x)
                if prev is None or d["a"] > prev["a"]:
                    row[x] = d

            text = Text()
            for y in range(h):
                if y:
                    text.append("\n")
                row = by_row.get(y)
                if not row:
                    text.append(" " * w)
                    continue
                row_styles = self._style_lut[y]
                col = 0
                for x in sorted(row):
                    if x > col:
                        text.append(" " * (x - col))
                    d = row[x]
                    text.append(d["ch"], style=row_styles[d["a"]])
                    col = x + 1
                if col < w:
                    text.append(" " * (w - col))
            return text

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
            margin: 1 2 0 2;
            border: round #769ff0;
            background: #141929;
            padding: 1 2;
        }
        #header {
            color: #e3e5e5;
            margin-bottom: 1;
        }
        #menu {
            color: #e3e5e5;
        }
        #hintbar {
            width: 84;
            margin: 1 2 1 2;
            color: #a3aed2;
            text-align: center;
        }
        """

        def __init__(self, ctx, tools):
            super().__init__()
            self.ctx = ctx
            self.tools = [m for m in tools if ctx.is_supported(m)]
            self.view = "tools"  # "tools" | <tool_name> | "installing" | "done"
            self.theme_idx = next(
                (i for i, t in enumerate(themes.THEMES) if t["id"] == ctx.theme["id"]),
                0,
            )
            self.font_idx = next(
                (i for i, f in enumerate(fonts.FONTS) if f["id"] == ctx.font["id"]),
                0,
            )
            self.installed_fonts = fonts.detect_installed_fonts()
            self.cursor = 0
            self._return_cursor = 0
            self.selected = set()
            self.defaults = {mod.NAME: context.default_options(mod, ctx) for mod in self.tools}
            self.opts = {
                mod.NAME: {
                    k: (list(v) if isinstance(v, list) else v)
                    for k, v in self.defaults[mod.NAME].items()
                }
                for mod in self.tools
            }
            self.installed = False
            self.missing_pkgs = []
            self.missing_pkg_cmds = []
            self.missing_pkg_display = ""
            self._busy_label = ""
            self._spinner_idx = 0
            self._spinner_timer = None
            self._chosen_tools = []
            self._row_line_offsets = {}
            self._header = None
            self._menu = None
            self._hint = None

        @property
        def theme_cfg(self):
            return themes.THEMES[self.theme_idx]

        @property
        def font_cfg(self):
            return fonts.FONTS[self.font_idx]

        def compose(self):
            yield RainBackground()
            yield Vertical(
                Static("", id="header"),
                Static("", id="menu"),
                id="panel",
            )
            yield Label("", id="hintbar")

        def on_mount(self):
            self._header = self.query_one("#header", Static)
            self._menu = self.query_one("#menu", Static)
            self._hint = self.query_one("#hintbar", Label)
            self._apply_layout()
            self._render()

        def on_resize(self, event):
            self._apply_layout()
            self._render()

        def _cycle_theme(self, delta=1):
            self.theme_idx = (self.theme_idx + delta) % len(themes.THEMES)
            self.ctx.theme = self.theme_cfg
            self._render()

        def _cycle_font(self, delta=1):
            self.font_idx = (self.font_idx + delta) % len(fonts.FONTS)
            self.ctx.font = self.font_cfg
            self._render()

        def _apply_layout(self):
            panel = self.query_one("#panel")
            hint = self.query_one("#hintbar")
            tw = self.size.width
            if tw >= 90:
                panel.styles.width = 84
                panel.styles.padding = (1, 2)
                hint.styles.width = 84
            else:
                narrow = max(tw - 4, 36)
                panel.styles.width = narrow
                panel.styles.padding = (0, 1)
                hint.styles.width = narrow

        def _inner_width(self):
            p = self.query_one("#panel")
            padx = p.styles.padding.left + p.styles.padding.right
            pw = p.styles.width.value if p.styles.width else (p.size.width or 80)
            return max(int(pw) - int(padx) - 2, 20)

        def _is_customized(self, name):
            return self.opts.get(name) != self.defaults.get(name)

        def _tool_rows(self):
            rows = [("theme", None), ("font", None), ("preview", None), ("spacer", None)]
            rows.extend(("tool", i) for i in range(len(self.tools)))
            rows.extend([("spacer", None), ("install", None)])
            return rows

        def _config_rows(self, mod):
            rows = []
            cur_opts = self.opts.get(mod.NAME, {})
            for idx, group in enumerate(context.get_tool_options(mod, self.ctx, cur_opts)):
                if idx > 0:
                    rows.append(("spacer", None))
                rows.append(("header", group))
                if group.get("help"):
                    rows.append(("help", group))
                for choice in group["choices"]:
                    rows.append(("choice", group, choice))
            return rows

        def _current_rows(self):
            if self.view == "tools":
                return self._tool_rows()
            if self.view in ("installing", "done"):
                return []
            mod = next((m for m in self.tools if m.NAME == self.view), None)
            return self._config_rows(mod) if mod else []

        def _first_selectable(self, rows):
            for i, r in enumerate(rows):
                if r[0] not in ("help", "spacer", "header", "preview"):
                    return i
            return 0

        def _wrap(self, text, width):
            width = max(int(width), 16)
            return textwrap.wrap(
                str(text), width=width, break_long_words=False, break_on_hyphens=False
            ) or [""]

        def _escape(self, text):
            return str(text).replace("[", "\\[")

        def _render_theme_preview(self, t, maxw):
            tbg = t["kitty"]["bg"]
            tfg = t["kitty"]["fg"]
            border = t["border"]
            cap, cap_fg = t["ss_cap"], t["ss_cap_fg"]
            dir_bg, dir_fg = t["ss_dir"], t["ss_dir_fg"]
            git_bg, lang_bg = t["ss_git"], t["ss_lang"]
            fg, accent, muted = t["ss_fg"], t["accent"], t["muted"]
            kcolors = t["kitty"]["colors"]

            if maxw < 64:
                dots = " ".join(f"[{c} on {tbg}]●[/]" for c in kcolors[1:7])
                p_line = (
                    f"   [{cap_fg} on {cap}]  [/]"
                    f"[{dir_fg} on {dir_bg}] ~/raindrops [/]"
                    f"[{fg} on {git_bg}]  main [/]"
                    f"[on {tbg}] [/][bold {dir_bg} on {tbg}]❯[/]"
                )
                c_line = f"   [{tfg} on {tbg}] {t['name']} [/][{muted} on {tbg}]· [/]{dots}[on {tbg}] [/]"
                return [p_line, c_line]

            card_w = 60
            title_txt = "─ preview · terminal + shell + starship + fastfetch "
            top_rem = card_w - len(title_txt)
            top = (
                f"  [{border} on {tbg}]╭─ [/]"
                f"[{muted} on {tbg}]preview · terminal + shell + starship + fastfetch [/]"
                f"[{border} on {tbg}]{'─' * top_rem}╮[/]"
            )

            prompt_row = (
                f"  [{border} on {tbg}]│[/][on {tbg}]  [/]"
                f"[{cap} on {tbg}]░▒▓[/]"
                f"[{cap_fg} on {cap}]   [/]"
                f"[{cap} on {dir_bg}][/]"
                f"[{dir_fg} on {dir_bg}] ~/raindrops [/]"
                f"[{dir_bg} on {git_bg}][/]"
                f"[{fg} on {git_bg}]  main [/]"
                f"[{git_bg} on {lang_bg}][/]"
                f"[{fg} on {lang_bg}]  3.14 [/]"
                f"[{lang_bg} on {tbg}][/][on {tbg}] [/]"
                f"[bold {dir_bg} on {tbg}]❯[/][on {tbg}] [/]"
                f"[{accent} on {tbg}]git[/][{tfg} on {tbg}] status[/]"
                f"[on {tbg}]{' ' * 5}[/][{border} on {tbg}]│[/]"
            )

            ff_top = (
                f"  [{border} on {tbg}]│[/][on {tbg}]  [/]"
                f"[{cap} on {tbg}]╭──────────┬────────────────────────────────────────────╮[/]"
                f"[on {tbg}] [/][{border} on {tbg}]│[/]"
            )

            os_val = f"{context.OS_LABELS.get(self.ctx.os, self.ctx.os)} · {t['name']}"[:42].ljust(43)
            ff_os = (
                f"  [{border} on {tbg}]│[/][on {tbg}]  [/]"
                f"[{cap} on {tbg}]│[/][{accent} on {tbg}]  OS     [/]"
                f"[{cap} on {tbg}]│[/][{tfg} on {tbg}] {os_val}[/]"
                f"[{cap} on {tbg}]│[/][on {tbg}] [/][{border} on {tbg}]│[/]"
            )

            norm_dots = f"[on {tbg}] [/]".join(f"[{c} on {tbg}]●[/]" for c in kcolors[1:7])
            bright_dots = f"[on {tbg}] [/]".join(f"[{c} on {tbg}]●[/]" for c in kcolors[9:15])
            ff_colors = (
                f"  [{border} on {tbg}]│[/][on {tbg}]  [/]"
                f"[{cap} on {tbg}]│[/][{accent} on {tbg}]  Colors [/]"
                f"[{cap} on {tbg}]│[/][on {tbg}] [/]"
                f"{norm_dots}[{muted} on {tbg}] · [/]{bright_dots}"
                f"[on {tbg}]{' ' * 18}[/][{cap} on {tbg}]│[/]"
                f"[on {tbg}] [/][{border} on {tbg}]│[/]"
            )

            ff_bot = (
                f"  [{border} on {tbg}]│[/][on {tbg}]  [/]"
                f"[{cap} on {tbg}]╰──────────┴────────────────────────────────────────────╯[/]"
                f"[on {tbg}] [/][{border} on {tbg}]│[/]"
            )
            bot = f"  [{border} on {tbg}]╰{'─' * card_w}╯[/]"
            return [top, prompt_row, ff_top, ff_os, ff_colors, ff_bot, bot]

        def _format_log_lines(self, ui, maxw):
            body_lines = []
            # Keep last 200 log entries so huge pacman/apt output stays fast
            for line in self.ctx.logs[-200:]:
                if not line:
                    body_lines.append("")
                    continue
                for wi, chunk in enumerate(self._wrap(line, maxw - 2)):
                    safe = self._escape(("    " + chunk) if wi > 0 else chunk)
                    if "✓" in line:
                        body_lines.append(f"[{ui['success']}]{safe}[/]")
                    elif "↺" in line:
                        body_lines.append(f"[{ui['secondary']}]{safe}[/]")
                    elif line.startswith("! ") or "!" in line[:4]:
                        body_lines.append(f"[{ui['warn']}]{safe}[/]")
                    elif line.startswith("$ "):
                        body_lines.append(f"[bold {ui['highlight']}]{safe}[/]")
                    elif line.startswith("-- "):
                        body_lines.append(f"[bold {ui['accent']}]{safe}[/]")
                    else:
                        body_lines.append(f"[{ui['text']}]{safe}[/]")
            return body_lines

        def _render_log_view(self, ui, t, os_label, dry_badge, maxw):
            if self.view == "installing":
                spin = SPINNER_FRAMES[self._spinner_idx % len(SPINNER_FRAMES)]
                self._header.update(
                    f"[bold {ui['highlight']}]{spin} {self._busy_label}[/]  "
                    f"[{ui['accent']} on {ui['ss_lang']}] {os_label} · {t['name']} [/]{dry_badge}"
                )
            else:
                self._header.update(
                    f"[bold {ui['highlight']}]raindrops[/] [{ui['secondary']}]· install summary[/]  "
                    f"[{ui['accent']} on {ui['ss_lang']}] {os_label} · {t['name']} [/]{dry_badge}"
                )

            body_lines = self._format_log_lines(ui, maxw)

            if self.view == "done" and self.missing_pkgs:
                body_lines.append(f"[bold {ui['warn']}]-- missing programs --[/]")
                for chunk in self._wrap(f"Not found on PATH: {', '.join(self.missing_pkgs)}", maxw - 2):
                    body_lines.append(f"  [{ui['warn']}]{self._escape(chunk)}[/]")
                if self.missing_pkg_display:
                    for wi, chunk in enumerate(self._wrap(self.missing_pkg_display, maxw - 4)):
                        prefix = "  $ " if wi == 0 else "    "
                        body_lines.append(f"[{ui['highlight']}]{prefix}{self._escape(chunk)}[/]")

            self._menu.update("\n".join(body_lines) or f"[{ui['secondary']}]Working...[/]")

            if self.view == "installing":
                self._hint.update("running... please wait")
                self.screen.scroll_end(animate=False)
            elif (self.missing_pkg_cmds or self.missing_pkg_display) and not self.ctx.dry_run:
                self._hint.update("p  install missing packages     ↑↓ scroll     Enter / Esc / q  exit")
            else:
                self._hint.update("↑↓ scroll     Enter / Esc / q  exit")

        def _render(self):
            if self._menu is None:
                return
            t = self.theme_cfg
            ui = themes.THEMES[0]
            os_label = context.OS_LABELS.get(self.ctx.os, self.ctx.os)
            dry_badge = f"  [bold {ui['error']}]DRY-RUN[/]" if self.ctx.dry_run else ""
            maxw = self._inner_width()

            if self.view in ("installing", "done"):
                self._render_log_view(ui, t, os_label, dry_badge, maxw)
                return

            rows = self._current_rows()
            if rows and self.cursor >= len(rows):
                self.cursor = self._first_selectable(rows)

            lines = []
            self._row_line_offsets = {}
            if self.view == "tools":
                self._header.update(
                    f"[bold {ui['highlight']}]raindrops[/] [{ui['secondary']}]· dotfiles installer[/]  "
                    f"[{ui['accent']} on {ui['ss_lang']}] {os_label} [/]{dry_badge}"
                )
                for i, row in enumerate(rows):
                    self._row_line_offsets[i] = len(lines)
                    active = i == self.cursor
                    kind = row[0]
                    if kind == "spacer":
                        lines.append("")
                    elif kind == "theme":
                        ptr = f"[bold {ui['highlight']}]❯[/]" if active else " "
                        swatches = (
                            f"[{t['kitty']['bg']}]██[/][{t['ss_cap']}]██[/]"
                            f"[{t['accent']}]██[/][{t['highlight']}]██[/]"
                            f"[{t['kitty']['colors'][2]}]██[/][{t['error']}]██[/]"
                        )
                        name_style = "bold #ffffff" if active else ui["text"]
                        arrow_l = f"[bold {ui['highlight']}]◀[/]" if active else f"[{ui['dim']}]◀[/]"
                        arrow_r = f"[bold {ui['highlight']}]▶[/]" if active else f"[{ui['dim']}]▶[/]"
                        count_tag = f"[{ui['dim']}]({self.theme_idx + 1}/{len(themes.THEMES)})[/]"
                        if maxw >= 58:
                            lines.append(
                                f"{ptr} [bold {ui['accent']}]Theme[/]  "
                                f"{arrow_l} [{name_style}]{t['name']}[/] {arrow_r}  "
                                f"{swatches}  {count_tag}"
                            )
                        else:
                            lines.append(
                                f"{ptr} [bold {ui['accent']}]Theme[/] {arrow_l} [{name_style}]{t['name']}[/] {arrow_r}"
                            )
                    elif kind == "font":
                        f = self.font_cfg
                        ptr = f"[bold {ui['highlight']}]❯[/]" if active else " "
                        name_style = "bold #ffffff" if active else ui["text"]
                        arrow_l = f"[bold {ui['highlight']}]◀[/]" if active else f"[{ui['dim']}]◀[/]"
                        arrow_r = f"[bold {ui['highlight']}]▶[/]" if active else f"[{ui['dim']}]▶[/]"
                        badge = (
                            f" [{ui['success']}]installed[/]"
                            if f["id"] in self.installed_fonts
                            else f" [{ui['dim']}]downloadable[/]"
                        )
                        count_tag = f"[{ui['dim']}]({self.font_idx + 1}/{len(fonts.FONTS)})[/]"
                        if maxw >= 58:
                            lines.append(
                                f"{ptr} [bold {ui['accent']}]Font [/]  "
                                f"{arrow_l} [{name_style}]{f['name']}[/] {arrow_r}"
                                f"{badge}  {count_tag}"
                            )
                        else:
                            lines.append(
                                f"{ptr} [bold {ui['accent']}]Font[/] {arrow_l} [{name_style}]{f['name']}[/] {arrow_r}"
                            )
                    elif kind == "preview":
                        lines.extend(self._render_theme_preview(t, maxw))
                    elif kind == "tool":
                        mod = self.tools[row[1]]
                        checked = mod.NAME in self.selected
                        cust = f" [{ui['highlight']}]*[/]" if self._is_customized(mod.NAME) else ""
                        has_opts = bool(context.get_tool_options(mod, self.ctx, self.opts.get(mod.NAME)))
                        ptr = f"[bold {ui['highlight']}]❯[/]" if active else " "
                        box = f"[bold {ui['highlight']}][✓][/]" if checked else f"[{ui['dim']}][ ][/]"
                        name_style = "bold #ffffff" if active else ui["text"]
                        desc = getattr(mod, "DESCRIPTION", "")
                        arrow = (
                            f" [{ui['accent']}]→[/]" if (has_opts and active)
                            else (f" [{ui['dim']}]→[/]" if has_opts else "")
                        )
                        inline_prefix_len = 8 + len(mod.NAME) + (2 if cust else 0) + (2 if has_opts else 0)
                        if desc and inline_prefix_len + len(desc) <= maxw:
                            lines.append(
                                f"{ptr} {box} [{name_style}]{mod.NAME}[/]{cust} "
                                f"[{ui['muted']}]{self._escape(desc)}[/]{arrow}"
                            )
                        else:
                            lines.append(f"{ptr} {box} [{name_style}]{mod.NAME}[/]{cust}{arrow}")
                            if desc:
                                for chunk in self._wrap(desc, maxw - 6):
                                    lines.append(f"      [{ui['muted']}]{self._escape(chunk)}[/]")
                    elif kind == "install":
                        n = len(self.selected)
                        ptr = f"[bold {ui['highlight']}]❯[/]" if active else " "
                        if n > 0:
                            action = "Preview install" if self.ctx.dry_run else "Install"
                            btn = (
                                f"[bold {ui['screen_bg']} on {ui['accent']}] {action} ({n} selected) [/]"
                                if active
                                else f"[bold {ui['accent']}]{action} ({n} selected)[/]"
                            )
                        else:
                            btn = f"[{ui['dim']}]Install (select at least one config)[/]"
                        lines.append(f"{ptr} {btn}")
                self._hint.update(
                    "↑↓ move   ←→ theme/font/options   Space/Enter toggle   t theme   f font   a all   Esc/q"
                )
            else:
                mod = next((m for m in self.tools if m.NAME == self.view), None)
                desc = getattr(mod, "DESCRIPTION", "") if mod else ""
                header_lines = [f"[bold {ui['highlight']}]{self.view}[/] [{ui['secondary']}]· options[/]"]
                if desc:
                    for chunk in self._wrap(desc, maxw):
                        header_lines.append(f"[{ui['muted']}]{self._escape(chunk)}[/]")
                self._header.update("\n".join(header_lines))
                opts = self.opts.get(self.view, {})
                for i, row in enumerate(rows):
                    self._row_line_offsets[i] = len(lines)
                    active = i == self.cursor
                    if row[0] == "spacer":
                        lines.append("")
                    elif row[0] == "header":
                        label = row[1]["label"].upper()
                        multi_tag = f"  [{ui['dim']}](multi-select)[/]" if row[1].get("multi") else ""
                        lines.append(f"  [bold {ui['accent']}]{label}[/]{multi_tag}")
                    elif row[0] == "help":
                        for chunk in self._wrap(row[1].get("help", ""), maxw - 2):
                            lines.append(f"  [italic {ui['muted']}]{self._escape(chunk)}[/]")
                    elif row[0] == "choice":
                        group, choice = row[1], row[2]
                        cur = opts.get(group["key"])
                        if group.get("multi"):
                            on = isinstance(cur, list) and choice in cur
                            mark = f"[bold {ui['highlight']}]■[/]" if on else f"[{ui['dim']}]□[/]"
                        else:
                            on = cur == choice
                            mark = f"[bold {ui['highlight']}]●[/]" if on else f"[{ui['dim']}]○[/]"
                        raw_label = group.get("labels", {}).get(choice, choice)
                        ptr = f"[bold {ui['highlight']}]❯[/]" if active else " "
                        lbl_style = "bold #ffffff" if active else (ui["text"] if on else ui["secondary"])
                        wrapped = self._wrap(raw_label, maxw - 6)
                        lines.append(f"{ptr}  {mark} [{lbl_style}]{self._escape(wrapped[0])}[/]")
                        for cont in wrapped[1:]:
                            lines.append(f"     [{lbl_style}]{self._escape(cont)}[/]")
                self._hint.update("↑↓ move   Space/Enter select   r reset   ←/Esc back")

            self._menu.update("\n".join(lines))

        def _move(self, delta):
            rows = self._current_rows()
            n = len(rows)
            if not n:
                return
            idx = self.cursor
            for _ in range(n):
                idx = (idx + delta) % n
                if rows[idx][0] not in ("help", "spacer", "header", "preview"):
                    break
            self.cursor = idx
            self._render()
            self._keep_cursor_visible()

        def _keep_cursor_visible(self):
            if self._menu is None:
                return
            screen = self.screen
            panel = self.query_one("#panel")
            pad_top = 0 if self.size.width < 90 else 1
            panel_content_top = panel.region.y + screen.scroll_offset.y
            header_h = self._header.size.height if self._header else 1
            first_menu_line = panel_content_top + 1 + pad_top + header_h + 1
            cursor_line = first_menu_line + self._row_line_offsets.get(self.cursor, self.cursor)
            view_h = screen.size.height
            max_scroll = max(0, screen.virtual_size.height - view_h)
            target = max(0, min(cursor_line - view_h // 2, max_scroll))
            screen.scroll_to(y=target, immediate=True)

        # ---- live background workers ----
        def _start_spinner(self, label):
            self._busy_label = label
            self._spinner_idx = 0
            if self._spinner_timer is None:
                self._spinner_timer = self.set_interval(0.1, self._tick_spinner)

        def _stop_spinner(self):
            if self._spinner_timer is not None:
                self._spinner_timer.stop()
                self._spinner_timer = None

        def _tick_spinner(self):
            if self.view == "installing":
                self._spinner_idx += 1
                self._render()

        def _refresh_missing_packages(self):
            pkg_keys = packages.resolve_packages_for_selection(self._chosen_tools, self.opts)
            self.missing_pkgs = packages.find_missing(pkg_keys)
            _, self.missing_pkg_cmds, self.missing_pkg_display = packages.build_install_commands(
                self.missing_pkgs,
                self.ctx.os,
                distro=self.ctx.distro,
                distro_like=self.ctx.distro_like,
            )

        def _finish_worker(self, mark_installed=True):
            self._stop_spinner()
            self.ctx.on_log = None
            self._refresh_missing_packages()
            if mark_installed:
                self.installed = not self.ctx.dry_run
            self.view = "done"
            self.cursor = 0
            self._render()
            self.screen.scroll_end(animate=False)

        def _run_selected_installs(self):
            self.ctx.theme = self.theme_cfg
            self.ctx.font = self.font_cfg
            self.ctx.buffered = True
            self.ctx.clear_logs()
            self._chosen_tools = [m for m in self.tools if m.NAME in self.selected]
            self.view = "installing"
            self._start_spinner("Installing configs...")
            self._render()

            def on_log(_msg):
                self.call_from_thread(self._render)

            self.ctx.on_log = on_log

            def worker():
                try:
                    for mod in self._chosen_tools:
                        self.ctx.log(f"-- {mod.NAME} --")
                        mod.install(self.ctx, self.opts.get(mod.NAME))
                        self.ctx.log("")
                except Exception as exc:
                    self.ctx.log(f"! error during install: {exc}")
                finally:
                    self.call_from_thread(self._finish_worker, True)

            threading.Thread(target=worker, daemon=True).start()

        def _run_package_installs(self):
            cmds = list(self.missing_pkg_cmds)
            missing = list(self.missing_pkgs)
            if not cmds and not self.missing_pkg_display:
                return

            # Briefly suspend TUI only if sudo needs an interactive password prompt
            if packages.needs_sudo_prompt(cmds):
                with self.suspend():
                    print("raindrops: sudo password required to install missing packages:")
                    res = subprocess.run(["sudo", "-v"])
                if res.returncode != 0:
                    self.ctx.log("! sudo authentication cancelled.")
                    self._render()
                    return

            self.view = "installing"
            self._start_spinner("Installing missing packages...")
            self.ctx.log("-- packages --")
            self._render()

            def on_line(text):
                self.ctx.logs.append(text)
                self.call_from_thread(self._render)

            def worker():
                try:
                    packages.stream_install_commands(
                        cmds,
                        on_line,
                        missing_keys=missing,
                        os_name=self.ctx.os,
                        distro=self.ctx.distro,
                        distro_like=self.ctx.distro_like,
                    )
                    shell_mod = next((m for m in self._chosen_tools if m.NAME == "shell"), None)
                    shell_opts = self.opts.get("shell") or {}
                    if shell_mod and shell_opts.get("default_shell") == "on" and hasattr(shell_mod, "set_default_shell"):
                        shell_mod.set_default_shell(
                            shell_opts.get("shell", "fish"),
                            self.ctx.os,
                            on_line,
                            dry_run=self.ctx.dry_run,
                        )
                    self.ctx.logs.append("")
                except Exception as exc:
                    on_line(f"! package install failed: {exc}")
                finally:
                    self.call_from_thread(self._finish_worker, False)

            threading.Thread(target=worker, daemon=True).start()

        def on_key(self, event):
            k = event.key
            if self.view == "installing":
                return

            if self.view == "done":
                if k == "p" and (self.missing_pkg_cmds or self.missing_pkg_display) and not self.ctx.dry_run:
                    self._run_package_installs()
                elif k in ("up", "k"):
                    self.screen.scroll_up(animate=False)
                elif k in ("down", "j"):
                    self.screen.scroll_down(animate=False)
                elif k in ("enter", "escape", "q", "space"):
                    self.exit()
                return

            rows = self._current_rows()
            row = rows[self.cursor] if rows and self.cursor < len(rows) else None

            if self.view == "tools":
                if k in ("up", "k"):
                    self._move(-1)
                elif k in ("down", "j"):
                    self._move(1)
                elif k == "t":
                    self._cycle_theme(1)
                elif k == "f":
                    self._cycle_font(1)
                elif k == "a":
                    all_names = {m.NAME for m in self.tools}
                    if all_names.issubset(self.selected):
                        self.selected.difference_update(all_names)
                    else:
                        self.selected.update(all_names)
                    self._render()
                elif k in ("left", "h"):
                    if row and row[0] == "theme":
                        self._cycle_theme(-1)
                    elif row and row[0] == "font":
                        self._cycle_font(-1)
                elif k in ("right", "l", "o"):
                    if row and row[0] == "theme":
                        self._cycle_theme(1)
                    elif row and row[0] == "font":
                        self._cycle_font(1)
                    elif row and row[0] == "tool":
                        mod = self.tools[row[1]]
                        if context.get_tool_options(mod, self.ctx, self.opts.get(mod.NAME)):
                            self._return_cursor = self.cursor
                            self.view = mod.NAME
                            self.cursor = self._first_selectable(self._config_rows(mod))
                            self._render()
                            self._keep_cursor_visible()
                elif k in ("enter", "space"):
                    if row and row[0] == "theme":
                        self._cycle_theme(1)
                    elif row and row[0] == "font":
                        self._cycle_font(1)
                    elif row and row[0] == "tool":
                        mod = self.tools[row[1]]
                        if mod.NAME in self.selected:
                            self.selected.discard(mod.NAME)
                        else:
                            self.selected.add(mod.NAME)
                        self._render()
                    elif row and row[0] == "install" and self.selected:
                        self._run_selected_installs()
                elif k in ("escape", "q"):
                    self.exit()
            else:
                if k in ("up", "k"):
                    self._move(-1)
                elif k in ("down", "j"):
                    self._move(1)
                elif k in ("enter", "space", "right", "l"):
                    if row and row[0] == "choice":
                        group, choice = row[1], row[2]
                        opts = self.opts[self.view]
                        key = group["key"]
                        if group.get("multi"):
                            cur = list(opts.get(key) or [])
                            if choice in cur:
                                cur.remove(choice)
                            else:
                                cur.append(choice)
                            opts[key] = cur
                        else:
                            opts[key] = choice
                        self.selected.add(self.view)
                        self._render()
                elif k == "r":
                    self.opts[self.view] = {
                        key: (list(v) if isinstance(v, list) else v)
                        for key, v in self.defaults[self.view].items()
                    }
                    self._render()
                elif k in ("left", "h", "escape"):
                    self.view = "tools"
                    self.cursor = self._return_cursor
                    self._render()
                    self._keep_cursor_visible()
                elif k == "q":
                    self.exit()


def run_textual(ctx, tools):
    app = RaindropsApp(ctx, tools)
    app.run()
    if app.installed:
        print("\ndone. Open a new shell to apply.")
    elif ctx.dry_run and ctx.logs:
        print("\ndry-run complete (no files were modified).")
