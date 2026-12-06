# raindrops

Personal dotfiles and a small installer for Linux, macOS, Android (Termux), and Windows (PowerShell).
Nothing gets downloaded or written unless you pick it.

![raindrops preview](assets/preview.gif)

## Install

Linux / macOS / Termux:
```sh
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh
```

Windows (PowerShell):
```powershell
irm https://raw.githubusercontent.com/amenyxia/raindrops/master/install.ps1 | iex
```

From a local checkout:
```sh
./install.sh                                      # interactive TUI
./install.sh --dry-run                            # preview without writing files
./install.sh --list                               # list tools, themes, and fonts
./install.sh all --theme amethyst --font firacode # install all supported configs with defaults
./install.sh terminal starship fastfetch          # install specific configs
./install.sh all --install-packages               # also install missing packages via OS package manager
./install.sh --no-tui                             # plain-text prompts instead of Textual
```

Non-interactive remote install:
```sh
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh -s -- all
```

## TUI keys

`install.sh` / `install.ps1` installs [Textual](https://github.com/Textualize/textual) into a temporary venv (cleaned up on exit) and falls back to plain-text prompts if Textual can't be installed.

- `↑` / `↓` (or `j` / `k`): move cursor
- `←` / `→` on **Theme** (or `t`): cycle color theme with a live preview card
- `←` / `→` on **Font** (or `f`): cycle monospace Nerd Font
- `Space` / `Enter`: toggle item or run install
- `→` (or `l` / `o`): open options for the highlighted tool
- `←` / `Esc`: go back
- `a`: toggle all tools
- `r`: reset current tool's options to defaults
- `p` (on summary screen): install missing packages for the tools you selected
- `q` / `Esc`: quit

## Themes and fonts

- **Themes (`--theme <id>`):** `raindrops` (default), `amethyst`, `catppuccin-mocha`, `emerald`, `ocean`, `indigo`, `nord`. Applied across Terminal, Fish, Starship, Fastfetch, btop, and PowerShell.
- **Fonts (`--font <id>`):** `jetbrains` (default), `firacode`, `meslo`, `cascadia`, `fantasque`, `hack`, `iosevka`. Installed fonts are detected via `fc-list`; missing fonts can optionally be downloaded into your user font directory.

## Included configs

| Tool | Platforms | What it sets up |
| --- | --- | --- |
| `btop` | Linux, macOS, Termux | `btop.conf` + theme file matched to the selected palette |
| `fastfetch` | All | Fastfetch 2.70+ config, 4 box styles (`boxed`, `outer-box`, `keys-only`, `plain`), theme colors, and logo modes (`os-png` downloads your distro PNG, `auto`, `raindrops-ascii`, or `custom`) |
| `fish` | Linux, macOS, Termux | `config.fish`, syntax colors (`conf.d/raindrops-theme.fish`), optional abbreviations, Starship init, and functions (`fish_greeting`, `llmcpy`, `img`, `extract`, `mkcd`, `cls`, `venv`, `unvenv`, `gs`, `up`) |
| `powershell` | Windows | `raindrops.ps1` sourced from your PowerShell profile: PSReadLine colors, `mkcd`/`up`/`gs`/`llmcpy`/`venv`/`unvenv`, Fastfetch greeting, Starship init |
| `starship` | All | Powerline prompt with `default`, `minimal`, and `mobile` profiles + shell wiring |
| `terminal` | All | Kitty, Ghostty, Alacritty (Linux/macOS/Windows), WezTerm (Linux/macOS/Windows), Foot (Wayland), or Termux (Android) with theme, Nerd Font, size, opacity, and decorations |

## Adding a tool

Add `.config/<tool>/install.py` exposing `NAME`, `DESCRIPTION`, optional `PLATFORMS` and `OPTIONS` (or `get_options(ctx, current_opts)`), and `install(ctx, options=None)`. It will be picked up automatically.

## Layout

```
install.sh              POSIX sh bootstrap (Linux / macOS / Termux)
install.ps1             PowerShell bootstrap (Windows)
install.py              CLI entrypoint
lib/
  context.py            OS/distro detection, filesystem/backup helpers, tool discovery
  tui.py                Textual TUI and rain background
  prompts.py            plain-text fallback prompters
  themes.py             color themes and per-tool renderers
  fonts.py              Nerd Font list, fc-list check, user-folder downloader
  packages.py           base-distro package manager commands
.config/
  btop/                 install.py
  fastfetch/            config.jsonc, config.nokitty.jsonc, ascii/*.txt, install.py
  fish/                 config.fish, functions/*.fish, install.py
  powershell/           install.py
  starship/             starship.toml, install.py
  terminal/             kitty/kitty.conf, install.py
```

## Notes

- Existing files are backed up under `~/.config/.raindrops-backups/<timestamp>/` before being overwritten.
- System packages are not touched unless you press `p` on the summary screen or pass `--install-packages`.
- Licensed under the [MIT License](LICENSE).
