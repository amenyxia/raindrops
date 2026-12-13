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

Pass CLI arguments remotely with `sh -s --`:
```sh
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh -s -- all
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh -s -- fastfetch starship --theme amethyst
curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh -s -- --cleanup
```

## CLI options

All flags work with `./install.sh`, `.\install.ps1`, `python3 install.py`, or `curl ... | sh -s -- <args>`:

| Argument / Flag | Description |
| --- | --- |
| *(none)* | Launch interactive TUI (falls back to plain-text prompts if Textual is unavailable) |
| `all` | Non-interactively install every config supported on this OS with default options |
| `<tool> [<tool> ...]` | Non-interactively install specific tool(s) (e.g. `fastfetch starship terminal`) |
| `-t`, `--theme <id>` | Set color theme (`raindrops`, `amethyst`, `catppuccin-mocha`, `emerald`, `ocean`, `indigo`, `nord`) |
| `-f`, `--font <id>` | Set monospace Nerd Font (`jetbrains`, `firacode`, `meslo`, `cascadia`, `fantasque`, `hack`, `iosevka`) |
| `-l`, `--list` | List supported tools, themes, and fonts for this OS and exit |
| `-n`, `--dry-run` | Show what would be backed up, written, or removed without touching disk |
| `--no-tui` | Use zero-dependency plain-text prompts instead of the Textual TUI |
| `--install-packages` | Also install missing programs for selected tools via your OS package manager (CLI mode) |
| `--cache` | Keep Textual cached in `~/.cache/raindrops` across runs (by default temp deps are deleted on exit) |
| `--cleanup` | Remove cached TUI dependencies (`~/.cache/raindrops` or `%LOCALAPPDATA%\raindrops`) |
| `--cleanup-backups` | Remove saved config backups (`~/.config/.raindrops-backups`) |
| `-h`, `--help` | Show CLI help |

Environment variables for `install.sh` / `install.ps1`:
- `REPO_URL`: override the git repo URL to clone
- `RAINDROPS_REMOTE=1`: force remote clone even when running `./install.sh` from a local checkout

## TUI keys

- `↑` / `↓` (or `j` / `k`): move cursor (or scroll install logs)
- `←` / `→` on **Theme** (or `t`): cycle color theme with a live preview card
- `←` / `→` on **Font** (or `f`): cycle monospace Nerd Font
- `Space` / `Enter`: toggle item or run install
- `→` (or `l` / `o`): open options for the highlighted tool
- `←` / `Esc`: go back
- `a`: toggle all tools
- `r`: reset current tool's options to defaults
- `p` (on summary screen): install missing packages with live logs inside the TUI
- `q` / `Esc`: quit

## Themes and fonts

- **Themes (`--theme <id>`):** `raindrops` (default), `amethyst`, `catppuccin-mocha`, `emerald`, `ocean`, `indigo`, `nord`. Applied across Terminal, Fish, Starship, Fastfetch, btop, and PowerShell.
- **Fonts (`--font <id>`):** `jetbrains` (default), `firacode`, `meslo`, `cascadia`, `fantasque`, `hack`, `iosevka`. Installed fonts are detected via `fc-list`; missing fonts can optionally be downloaded into your user font directory.

## Included configs

| Tool | Platforms | What it sets up |
| --- | --- | --- |
| `btop` | Linux, macOS, Termux | `btop.conf` + theme file matched to the selected palette |
| `fastfetch` | All | Auto-adapts to installed Fastfetch 2.x version, 4 box styles (`boxed`, `outer-box`, `keys-only`, `plain`), theme colors, and logo modes (`os-png` downloads your distro PNG, `auto`, `raindrops-ascii`, or `custom`) |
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
  tui.py                Textual TUI, rain background, live install/package log streaming
  prompts.py            plain-text fallback prompters
  themes.py             color themes and per-tool renderers
  fonts.py              Nerd Font list, fc-list check, user-folder downloader
  packages.py           base-distro package manager detection and streaming runner
.config/
  btop/                 install.py
  fastfetch/            config.jsonc, config.nokitty.jsonc, ascii/*.txt, install.py
  fish/                 config.fish, functions/*.fish, install.py
  powershell/           install.py
  starship/             starship.toml, install.py
  terminal/             kitty/kitty.conf, install.py
```

## Cleanup & backups

- Remote repo clones (sparse checkout skipping `assets/`) and temporary TUI dependencies live in a temp folder and are deleted automatically on exit.
- Pass `--cache` if you want to keep Textual cached in `~/.cache/raindrops` (`%LOCALAPPDATA%\raindrops` on Windows) across runs, and `--cleanup` to remove it later.
- Existing config files are backed up under `~/.config/.raindrops-backups/<timestamp>/` before overwriting. Run `./install.sh --cleanup-backups` to clear saved backups.
- System packages are not touched unless you press `p` on the summary screen or pass `--install-packages`. Supports `pacman`, `apt-get`, `dnf`, `rpm-ostree`, `yum`, `tdnf`, `zypper`, `apk`, `xbps-install`, `emerge`, `eopkg`, `nix-env`, `guix`, `urpmi`, `swupd`, `opkg`, `pkg_add`, `brew`, `pkg`, and `winget`, with automatic EPEL enablement on RHEL-family distros and GitHub release fallbacks for `fastfetch`, `starship`, and `btop` when a distro repo does not carry them.
- Licensed under the [MIT License](LICENSE).
