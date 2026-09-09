# raindrops

Dotfiles + a curl-able installer. One line installs only the configs you pick.

```sh
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh
```

The installer is a POSIX-sh bootstrap that finds Python 3, clones the repo
to a temp folder, installs [Textual](https://github.com/Textualize/textual)
into the temp clone (no system-package changes), and runs a keyboard-driven
Textual TUI. There you multi-select which configs to install, then configure
each config's options — entirely with arrow keys and Enter:

- **↑ / ↓** move the cursor
- **Enter** select / toggle the highlighted item
- **→** descend into the highlighted config's options
- **←** ascend back to the config list
- **Esc** cancel

The TUI dresses the brand: an animated field of **raindrops** (cyan→blue
gradient, falling behind the config panel, raining over the blank space around
it) and a **responsive** layout — on narrow/mobile terminals the panel shrinks
and description lines truncate so nothing overflows horizontally. The rain
spans the **full terminal width** (it keeps its width even when a vertical
scrollbar appears), so it rains across the whole screen — including the column
the scrollbar occupies. The rain is **pinned to the terminal's top edge**
(its start location), so it persistently covers the full terminal height even
as the panel content scrolls beneath it.

Vertically, scrolling is **driven by the arrow keys**: moving the cursor up /
down auto-scrolls the view, keeping the highlighted row in the **middle** of
the visible window (like vim / less), rather than pinning it to the bottom
edge. The screen also has `overflow-y: auto`, so a short terminal that is too
tall for the content gets a vertical scrollbar, but the primary, comfortable
way to scroll is the ↑ / ↓ cursor movement — the rain background stays pinned
while the config panel content scrolls.

## Tools

- **fish** — `config.fish` + optional functions (`fish_greeting`, `mkcd`,
  `extract`, `gs`) + a toggle for the starship line
- **starship** — `starship.toml` with a profile picker (default / minimal /
  mobile); on Windows it wires starship into the PowerShell profile
- **fastfetch** — JSON5/JSONC configs, logo routes (auto / random set /
  fixed per-OS), starship-matched colors, compact / full modules

## How it works

```
install.sh  → find python3 + git
            → git clone --depth 1 <repo> $TMPREPO
            → pip install --target $TMPREPO/.deps textual
            → PYTHONPATH=$TMPREPO/.deps python3 $TMPREPO/install.py
```

Each tool lives in `.config/<tool>/` with its dotfiles plus an `install.py`
exposing a generic `OPTIONS` model (groups of choices, single- or multi-select),
`collect_options` (the no-dependency fallback), and `install(ctx, options)`.
The runtime discovers installers automatically — drop a new
`.config/<tool>/install.py` and it appears in the picker with no changes to
the runtime.

## Layout

```
install.sh            bootstrap (sh)
install.py            Textual runtime + tool discovery + fallback prompters
tuitui.py             no-dependency prompt helpers (fallback)
.config/
  fish/               config.fish + functions/*.fish + install.py
  starship/           starship.toml + install.py
  fastfetch/          config.jsonc, config.nokitty.jsonc, logos/*.png + install.py
```

## Notes

- Writable areas: the temp clone and `~/.config` (plus `~/logo.png` for
  fastfetch). No system packages are modified.
- Windows: fish isn't used; PowerShell is the forced shell. starship and
  fastfetch still apply.
- A non-interactive run (e.g. `</dev/null`) falls back to the no-dependency
  prompters instead of the Textual TUI.
- `python3 install.py all` (or `sh install.sh all`) auto-installs every config
  with default options — no TUI, no prompts.
- `sh install.sh <tool>` (e.g. `sh install.sh starship`) installs just that
  config with defaults. The bootstrap forwards all shell arguments to the
  Python runtime.
