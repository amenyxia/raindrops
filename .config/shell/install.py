"""Shell installer (Fish, Zsh, Bash, PowerShell) with optional default-shell switching."""
import os
import shutil
import subprocess

from lib import themes

NAME = "shell"
DESCRIPTION = "Shell config (Fish / Zsh / Bash / Nushell / PowerShell, functions, theme, default shell)"
PLATFORMS = {"linux", "macos", "android", "windows"}

FISH_FUNCS = [
    "fish_greeting",
    "llmcpy",
    "img",
    "mkcd",
    "extract",
    "gs",
    "cls",
    "venv",
    "unvenv",
    "up",
]

FISH_FUNC_LABELS = {
    "fish_greeting": "fish_greeting: clear + fastfetch",
    "llmcpy": "llmcpy: copy all text files in a dir to clipboard",
    "img": "img: save clipboard image to file (Kitty)",
    "mkcd": "mkcd: mkdir -p and cd into it",
    "extract": "extract: unpack tar/zip/7z/rar/zst archives",
    "gs": "gs: git status shorthand",
    "cls": "cls: clear shorthand",
    "venv": "venv: activate .venv or venv",
    "unvenv": "unvenv: deactivate active virtualenv",
    "up": "up: cd up N parent directories",
}

ALL_SHELL_LABELS = {
    "fish": "Fish (autosuggestions, syntax theme, functions, abbreviations)",
    "zsh": "Zsh (raindrops.zsh sourced from ~/.zshrc, helpers, aliases)",
    "bash": "Bash (raindrops.bash sourced from ~/.bashrc, helpers, aliases)",
    "nushell": "Nushell (structured shell; Linux, macOS, Windows, Termux)",
    "powershell": "PowerShell (PSReadLine colors, helper functions, greeting)",
}

POSIX_HELPERS = r"""# Helper functions
mkcd() {
    [ -z "$1" ] && { echo "usage: mkcd <dir>" >&2; return 1; }
    mkdir -p "$1" && cd "$1" || return 1
}

up() {
    local n="${1:-1}"
    local path=""
    local i=0
    while [ "$i" -lt "$n" ]; do
        path="../$path"
        i=$((i + 1))
    done
    cd "${path:-..}" || return 1
}

gs() { git status -sb "$@"; }
cls() { clear; }

venv() {
    local dir="${1:-}"
    if [ -n "$dir" ] && [ -f "$dir/bin/activate" ]; then
        . "$dir/bin/activate"
        return 0
    fi
    for d in .venv venv; do
        if [ -f "$d/bin/activate" ]; then
            . "$d/bin/activate"
            return 0
        fi
    done
    echo "venv: no .venv or venv directory found here." >&2
    return 1
}

unvenv() {
    if type deactivate >/dev/null 2>&1; then
        deactivate
    else
        echo "unvenv: no active virtualenv." >&2
        return 1
    fi
}

extract() {
    [ -z "$1" ] && { echo "usage: extract <archive>" >&2; return 1; }
    [ ! -f "$1" ] && { echo "extract: file not found: $1" >&2; return 1; }
    case "$1" in
        *.tar.bz2|*.tbz2) tar xjf "$1" ;;
        *.tar.gz|*.tgz)   tar xzf "$1" ;;
        *.tar.xz|*.txz)   tar xJf "$1" ;;
        *.tar.zst)        tar --zstd -xf "$1" ;;
        *.tar)            tar xf "$1" ;;
        *.bz2)            bunzip2 "$1" ;;
        *.gz)             gunzip "$1" ;;
        *.zip)            unzip "$1" ;;
        *.7z)             7z x "$1" ;;
        *.rar)            unrar x "$1" ;;
        *)                echo "extract: unsupported archive: $1" >&2; return 1 ;;
    esac
}
"""

POSIX_ALIASES = """# Common aliases
alias ll='ls -la'
alias ..='cd ..'
alias ...='cd ../..'
alias ga='git add'
alias gc='git commit'
alias gd='git diff'
alias gl='git log --oneline -n 20'
alias gp='git push'
"""

POSIX_GREETING = """# Fastfetch greeting
if command -v fastfetch >/dev/null 2>&1; then
    clear
    if [ -n "$KITTY_WINDOW_ID" ] || [ "$TERM" = "xterm-kitty" ]; then
        if [ -f "$HOME/.config/fastfetch/config.jsonc" ]; then
            if [ -n "$SSH_CONNECTION" ] || [ -n "$SSH_TTY" ]; then
                fastfetch -c "$HOME/.config/fastfetch/config.jsonc" --logo-type kitty
            else
                fastfetch -c "$HOME/.config/fastfetch/config.jsonc"
            fi
        else
            fastfetch
        fi
    elif [ -f "$HOME/.config/fastfetch/config.nokitty.jsonc" ]; then
        fastfetch -c "$HOME/.config/fastfetch/config.nokitty.jsonc"
    else
        fastfetch
    fi
fi
"""

HELPERS_PS1 = r"""function mkcd {
    param([Parameter(Mandatory=$true)][string]$Path)
    New-Item -ItemType Directory -Path $Path -Force | Out-Null
    Set-Location -Path $Path
}

function up {
    param([int]$Levels = 1)
    if ($Levels -lt 1) { return }
    Set-Location (("../" * $Levels))
}

function gs {
    git status @args
}

function venv {
    param([string]$Dir = "")
    $candidates = if ($Dir) { @($Dir) } else { @(".venv", "venv") }
    foreach ($c in $candidates) {
        $act = Join-Path $c "Scripts\Activate.ps1"
        if (Test-Path $act) {
            & $act
            return
        }
    }
    Write-Warning "venv: no .venv or venv directory found here."
}

function unvenv {
    if (Get-Command deactivate -ErrorAction SilentlyContinue) {
        deactivate
    } else {
        Write-Warning "unvenv: no active virtualenv."
    }
}

function llmcpy {
    param([string]$Root = ".")
    if (-not (Test-Path $Root -PathType Container)) {
        Write-Error "llmcpy: directory not found: $Root"
        return
    }
    $skip = @('\.git\', '\node_modules\', '\.venv\', '\venv\', '\__pycache__\', '\dist\', '\build\', '\target\')
    $binExt = @('.png','.jpg','.jpeg','.gif','.webp','.ico','.pdf','.zip','.7z','.gz','.tar','.exe','.dll','.so','.pyc','.woff','.woff2','.ttf','.otf','.mp3','.mp4','.bin')
    $sb = [System.Text.StringBuilder]::new()
    $count = 0
    Get-ChildItem -Path $Root -Recurse -File -ErrorAction SilentlyContinue | Sort-Object FullName | ForEach-Object {
        $full = $_.FullName
        foreach ($s in $skip) { if ($full.Contains($s)) { return } }
        if ($binExt -contains $_.Extension.ToLowerInvariant()) { return }
        try {
            $content = Get-Content -Path $full -Raw -ErrorAction Stop
            if ($null -ne $content -and -not $content.Contains("`0")) {
                $rel = [System.IO.Path]::GetRelativePath((Resolve-Path $Root).Path, $full)
                [void]$sb.AppendLine("")
                [void]$sb.AppendLine("=== File: $rel ===")
                [void]$sb.AppendLine($content)
                $count++
            }
        } catch {}
    }
    $out = $sb.ToString()
    Set-Clipboard -Value $out
    Write-Host "llmcpy: copied $count text file(s) ($($out.Length) chars) to clipboard" -ForegroundColor Cyan
}
"""

GREETING_PS1 = """if (Get-Command fastfetch -ErrorAction SilentlyContinue) {
    Clear-Host
    $ffCfg = Join-Path $HOME ".config\\fastfetch\\config.nokitty.jsonc"
    if (Test-Path $ffCfg) {
        fastfetch -c $ffCfg
    } else {
        fastfetch
    }
}
"""

STARSHIP_PS1 = """if (Get-Command starship -ErrorAction SilentlyContinue) {
    Invoke-Expression (&starship init powershell)
}
"""


def _default_shell(os_name):
    return "powershell" if os_name == "windows" else "fish"


def _shells_for_os(os_name):
    if os_name == "windows":
        return ["powershell", "nushell"]
    return ["fish", "zsh", "bash", "nushell"]


def get_options(ctx, current_opts=None):
    current_opts = current_opts or {}
    default_sh = _default_shell(ctx.os)
    sh_choices = _shells_for_os(ctx.os)
    sh_labels = {s: ALL_SHELL_LABELS[s] for s in sh_choices}

    sh = current_opts.get("shell", default_sh)
    if sh not in sh_choices:
        sh = default_sh

    opts = [
        {
            "key": "shell",
            "label": "Shell",
            "help": "Pick which shell to configure",
            "choices": sh_choices,
            "labels": sh_labels,
            "default": default_sh,
        },
    ]

    if sh == "fish":
        opts.extend([
            {
                "key": "functions",
                "label": "Functions to install",
                "help": "Installed as separate files in ~/.config/fish/functions/",
                "choices": FISH_FUNCS,
                "labels": FISH_FUNC_LABELS,
                "multi": True,
                "default": list(FISH_FUNCS),
            },
            {
                "key": "abbreviations",
                "label": "Shell abbreviations",
                "help": "Common git and navigation abbreviations (ga, gc, gd, gl, gp, ll, ..)",
                "choices": ["on", "off"],
                "labels": {"on": "on (include abbreviations)", "off": "off"},
                "default": "on",
            },
            {
                "key": "starship_line",
                "label": "Starship prompt init",
                "help": "Source starship in interactive fish sessions",
                "choices": ["on", "off"],
                "labels": {"on": "on (starship init fish | source)", "off": "off"},
                "default": "on",
            },
            {
                "key": "syntax_theme",
                "label": "Syntax highlight theme",
                "help": "Write ~/.config/fish/conf.d/raindrops-theme.fish using the selected theme",
                "choices": ["on", "off"],
                "labels": {"on": "on (apply theme colors)", "off": "off (keep fish defaults)"},
                "default": "on",
            },
            {
                "key": "default_shell",
                "label": "Set as default shell",
                "help": "Run chsh / usermod to make fish your login shell",
                "choices": ["on", "off"],
                "labels": {"on": "on (switch default login shell to fish)", "off": "off (keep current shell)"},
                "default": "on",
            },
        ])
    elif sh in ("zsh", "bash"):
        rc_name = "~/.zshrc" if sh == "zsh" else "~/.bashrc"
        opts.extend([
            {
                "key": "aliases",
                "label": "Shell aliases",
                "help": "Common git and navigation aliases (ga, gc, gd, gl, gp, ll, ..)",
                "choices": ["on", "off"],
                "labels": {"on": "on (include aliases)", "off": "off"},
                "default": "on",
            },
            {
                "key": "greeting",
                "label": "Fastfetch greeting",
                "help": "Clear screen and run fastfetch on interactive shell startup",
                "choices": ["on", "off"],
                "labels": {"on": "on", "off": "off"},
                "default": "on",
            },
            {
                "key": "starship_line",
                "label": "Starship prompt init",
                "help": f"Initialize starship from {rc_name}",
                "choices": ["on", "off"],
                "labels": {"on": f"on (eval \"$(starship init {sh})\")", "off": "off"},
                "default": "on",
            },
            {
                "key": "default_shell",
                "label": "Set as default shell",
                "help": f"Run chsh / usermod to make {sh} your login shell",
                "choices": ["on", "off"],
                "labels": {"on": f"on (switch default login shell to {sh})", "off": "off (keep current shell)"},
                "default": "on",
            },
        ])
    elif sh == "nushell":
        opts.extend([
            {
                "key": "syntax_theme",
                "label": "Syntax highlight theme",
                "help": "Apply the selected color theme to Nushell color_config",
                "choices": ["on", "off"],
                "labels": {"on": "on (apply theme colors)", "off": "off (keep defaults)"},
                "default": "on",
            },
            {
                "key": "aliases",
                "label": "Shell aliases & helpers",
                "help": "Include mkcd, gs, cls, and common git/navigation aliases",
                "choices": ["on", "off"],
                "labels": {"on": "on (include aliases & helpers)", "off": "off"},
                "default": "on",
            },
            {
                "key": "greeting",
                "label": "Fastfetch greeting",
                "help": "Clear screen and run fastfetch on startup if installed",
                "choices": ["on", "off"],
                "labels": {"on": "on", "off": "off"},
                "default": "on",
            },
            {
                "key": "starship_line",
                "label": "Starship prompt init",
                "help": "Generate Starship autoload script from env.nu",
                "choices": ["on", "off"],
                "labels": {"on": "on (starship init nu)", "off": "off"},
                "default": "on",
            },
        ])
        if ctx.os != "windows":
            opts.append({
                "key": "default_shell",
                "label": "Set as default shell",
                "help": "Run chsh / usermod to make nu your login shell",
                "choices": ["on", "off"],
                "labels": {"on": "on (switch default login shell to nu)", "off": "off (keep current shell)"},
                "default": "on",
            })
    elif sh == "powershell":
        opts.extend([
            {
                "key": "psreadline_theme",
                "label": "PSReadLine syntax theme",
                "help": "Apply the selected color theme to PSReadLine",
                "choices": ["on", "off"],
                "labels": {"on": "on (apply theme colors)", "off": "off (keep defaults)"},
                "default": "on",
            },
            {
                "key": "greeting",
                "label": "Fastfetch greeting",
                "help": "Clear screen and run fastfetch on startup if installed",
                "choices": ["on", "off"],
                "labels": {"on": "on", "off": "off"},
                "default": "on",
            },
            {
                "key": "starship_line",
                "label": "Starship prompt init",
                "help": "Initialize starship if installed",
                "choices": ["on", "off"],
                "labels": {"on": "on (Invoke-Expression (&starship init powershell))", "off": "off"},
                "default": "on",
            },
        ])

    return opts


def _current_login_shell():
    try:
        import pwd
        return pwd.getpwuid(os.getuid()).pw_shell
    except Exception:
        return os.environ.get("SHELL", "")


def _current_user():
    try:
        import pwd
        return pwd.getpwuid(os.getuid()).pw_name
    except Exception:
        return os.environ.get("USER", "")


def _is_root():
    return hasattr(os, "geteuid") and os.geteuid() == 0


def set_default_shell(shell_name, os_name, log, dry_run=False):
    """Switch the current user's login shell to shell_name if installed and not already set."""
    bin_map = {"fish": "fish", "zsh": "zsh", "bash": "bash", "nushell": "nu"}
    if os_name == "windows" or shell_name not in bin_map:
        return False

    bin_name = bin_map[shell_name]
    shell_path = shutil.which(bin_name)
    if not shell_path:
        log(f"  note: {shell_name} is not installed yet; install packages to switch default shell.")
        return False

    cur = _current_login_shell()
    if cur and os.path.basename(cur) == bin_name:
        log(f"  ✓ default shell is already {bin_name} ({cur})")
        return True

    if dry_run:
        log(f"  ✓ [dry-run] would set default shell to {shell_path}")
        return True

    if os_name == "android":
        if shutil.which("chsh"):
            res = subprocess.run(["chsh", "-s", bin_name], capture_output=True, text=True)
            if res.returncode == 0:
                log(f"  ✓ default shell set to {bin_name}")
                return True
        log(f"  ! could not switch default shell automatically; run: chsh -s {bin_name}")
        return False

    # Ensure shell_path is listed in /etc/shells when present
    if os.path.isfile("/etc/shells"):
        try:
            with open("/etc/shells", encoding="utf-8") as f:
                listed = {line.strip() for line in f if line.strip() and not line.lstrip().startswith("#")}
        except OSError:
            listed = set()
        if shell_path not in listed:
            if _is_root():
                try:
                    with open("/etc/shells", "a", encoding="utf-8") as f:
                        f.write(shell_path + "\n")
                except OSError:
                    pass
            elif shutil.which("sudo"):
                subprocess.run(
                    ["sudo", "-n", "sh", "-c", f'printf "%s\\n" "$1" >> /etc/shells', "_", shell_path],
                    capture_output=True,
                )

    user = _current_user()
    cmds = []
    if _is_root():
        if shutil.which("chsh"):
            cmds.append(["chsh", "-s", shell_path])
        if shutil.which("usermod") and user:
            cmds.append(["usermod", "-s", shell_path, user])
    else:
        if shutil.which("sudo") and user:
            if shutil.which("chsh"):
                cmds.append(["sudo", "-n", "chsh", "-s", shell_path, user])
            if shutil.which("usermod"):
                cmds.append(["sudo", "-n", "usermod", "-s", shell_path, user])

    for cmd in cmds:
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if res.returncode == 0:
                log(f"  ✓ default shell set to {shell_path}")
                return True
        except (OSError, subprocess.SubprocessError):
            continue

    hint = f"sudo chsh -s {shell_path} {user}" if shutil.which("chsh") else f"sudo usermod -s {shell_path} {user}"
    log(f"  ! could not change default shell non-interactively; run: {hint}")
    return False


def _strip_block(text, name):
    import re
    return re.sub(rf"\n?[ \t]*# --- {name}_START ---.*?# --- {name}_END ---\n?", "\n", text, flags=re.DOTALL)


def _remove_markers(text, name):
    import re
    text = re.sub(rf"[ \t]*# --- {name}_START ---\n?", "", text)
    return re.sub(rf"[ \t]*# --- {name}_END ---\n?", "", text)


def _install_fish(ctx, options):
    import re
    chosen = options.get("functions", list(FISH_FUNCS))
    abbrevs = options.get("abbreviations", "on")
    starship = options.get("starship_line", "on")
    syntax_theme = options.get("syntax_theme", "on")
    default_sh = options.get("default_shell", "on")

    src_dir = os.path.join(ctx.repo, ".config", "shell", "fish")
    dest_dir = os.path.join(ctx.config_dir, "fish")
    fn_dir = os.path.join(dest_dir, "functions")
    confd_dir = os.path.join(dest_dir, "conf.d")

    with open(os.path.join(src_dir, "config.fish"), encoding="utf-8") as f:
        txt = f.read()

    txt = _strip_block(txt, "ABBREVIATIONS") if abbrevs == "off" else _remove_markers(txt, "ABBREVIATIONS")
    txt = _strip_block(txt, "STARSHIP") if starship in ("off", "2") else _remove_markers(txt, "STARSHIP")
    txt = re.sub(r"\n{3,}", "\n\n", txt).rstrip() + "\n"

    ctx.write_file(os.path.join(dest_dir, "config.fish"), txt, backup=True)

    for fn in chosen:
        src_fn = os.path.join(src_dir, "functions", f"{fn}.fish")
        if os.path.isfile(src_fn):
            ctx.copy_file(src_fn, os.path.join(fn_dir, f"{fn}.fish"), backup=True)

    if syntax_theme == "on":
        active_theme = getattr(ctx, "theme", None) or themes.get_theme()
        ctx.write_file(
            os.path.join(confd_dir, "raindrops-theme.fish"),
            themes.render_fish_theme(active_theme),
            backup=True,
        )

    if default_sh == "on":
        set_default_shell("fish", ctx.os, ctx.log, dry_run=ctx.dry_run)

    ctx.log(f"shell (fish) ready ({len(chosen)} function(s), abbreviations: {abbrevs}, starship: {starship}).")


def _install_posix(ctx, sh, options):
    aliases = options.get("aliases", "on")
    greeting = options.get("greeting", "on")
    starship = options.get("starship_line", "on")
    default_sh = options.get("default_shell", "on")

    parts = [
        f"# raindrops {sh} config\n",
        'export PATH="$HOME/.local/bin:/usr/local/bin:$PATH"\n',
        POSIX_HELPERS,
    ]
    if aliases == "on":
        parts.append(POSIX_ALIASES)
    if greeting == "on":
        parts.append(POSIX_GREETING)
    if starship == "on":
        parts.append(f'if command -v starship >/dev/null 2>&1; then\n    eval "$(starship init {sh})"\nfi\n')

    dest = os.path.join(ctx.config_dir, sh, f"raindrops.{sh}")
    ctx.write_file(dest, "\n".join(parts), backup=True)

    rc_file = os.path.join(ctx.home, ".zshrc" if sh == "zsh" else ".bashrc")
    source_line = f'[ -f "$HOME/.config/{sh}/raindrops.{sh}" ] && . "$HOME/.config/{sh}/raindrops.{sh}"'
    if ctx.ensure_line(rc_file, source_line, backup=True):
        ctx.log(f"  ✓ sourced raindrops.{sh} from {ctx.short_path(rc_file)}")

    if default_sh == "on":
        set_default_shell(sh, ctx.os, ctx.log, dry_run=ctx.dry_run)

    ctx.log(f"shell ({sh}) ready (aliases: {aliases}, greeting: {greeting}, starship: {starship}).")


def _install_powershell(ctx, options):
    psreadline = options.get("psreadline_theme", "on")
    greeting = options.get("greeting", "on")
    starship = options.get("starship_line", options.get("starship", "on"))
    active_theme = getattr(ctx, "theme", None) or themes.get_theme()

    parts = [f"# PowerShell config ({active_theme['name']})\n"]
    if psreadline == "on":
        parts.append(themes.render_powershell_colors(active_theme))
    parts.append(HELPERS_PS1)
    if greeting == "on":
        parts.append(GREETING_PS1)
    if starship == "on":
        parts.append(STARSHIP_PS1)

    dest = os.path.join(ctx.config_dir, "powershell", "raindrops.ps1")
    ctx.write_file(dest, "\n".join(parts), backup=True)

    source_line = '. "$HOME\\.config\\powershell\\raindrops.ps1"'
    targets = [os.path.join(ctx.home, "Documents", "PowerShell", "Microsoft.PowerShell_profile.ps1")]
    ps5_dir = os.path.join(ctx.home, "Documents", "WindowsPowerShell")
    if os.path.isdir(ps5_dir):
        targets.append(os.path.join(ps5_dir, "Microsoft.PowerShell_profile.ps1"))

    for prof in targets:
        if ctx.ensure_line(prof, source_line, backup=True):
            ctx.log(f"  ✓ sourced raindrops.ps1 from {ctx.short_path(prof)}")

    ctx.log(f"shell (powershell) ready (theme: {active_theme['name']}, greeting: {greeting}, starship: {starship}).")


def _nushell_config_dir(ctx):
    if ctx.os == "windows":
        base = os.environ.get("APPDATA") or os.path.join(ctx.home, "AppData", "Roaming")
        return os.path.join(base, "nushell")
    if ctx.os == "macos" and not os.environ.get("XDG_CONFIG_HOME"):
        return os.path.join(ctx.home, "Library", "Application Support", "nushell")
    return os.path.join(ctx.config_dir, "nushell")


def _render_nushell_theme(theme):
    t = theme
    return (
        f"# Theme: {t['name']}\n"
        "$env.config.color_config = {\n"
        f"    separator: \"{t['secondary']}\"\n"
        f"    leading_trailing_space_bg: {{ attr: n }}\n"
        f"    header: {{ fg: \"{t['accent']}\" attr: b }}\n"
        f"    empty: \"{t['secondary']}\"\n"
        f"    bool: \"{t['highlight']}\"\n"
        f"    int: \"{t['accent']}\"\n"
        f"    filesize: \"{t['highlight']}\"\n"
        f"    duration: \"{t['highlight']}\"\n"
        f"    date: \"{t['accent']}\"\n"
        f"    range: \"{t['accent']}\"\n"
        f"    float: \"{t['accent']}\"\n"
        f"    string: \"{t['text']}\"\n"
        f"    nothing: \"{t['secondary']}\"\n"
        f"    binary: \"{t['secondary']}\"\n"
        f"    cell-path: \"{t['text']}\"\n"
        f"    row_index: {{ fg: \"{t['secondary']}\" attr: b }}\n"
        f"    record: \"{t['text']}\"\n"
        f"    list: \"{t['text']}\"\n"
        f"    block: \"{t['text']}\"\n"
        f"    hints: \"{t['secondary']}\"\n"
        f"    shape_garbage: {{ fg: \"{t['error']}\" attr: b }}\n"
        f"    shape_bool: \"{t['highlight']}\"\n"
        f"    shape_int: \"{t['accent']}\"\n"
        f"    shape_float: \"{t['accent']}\"\n"
        f"    shape_string: \"{t['highlight']}\"\n"
        f"    shape_internalcall: {{ fg: \"{t['accent']}\" attr: b }}\n"
        f"    shape_external: \"{t['accent']}\"\n"
        f"    shape_externalarg: \"{t['text']}\"\n"
        f"    shape_flag: \"{t['highlight']}\"\n"
        f"    shape_pipe: {{ fg: \"{t['accent']}\" attr: b }}\n"
        f"    shape_filepath: \"{t['highlight']}\"\n"
        f"    shape_directory: \"{t['accent']}\"\n"
        f"    shape_variable: \"{t['accent']}\"\n"
        "}\n"
    )


NUSHELL_HELPERS = """# Helper commands and aliases
def --env mkcd [dir: path] {
    mkdir $dir
    cd $dir
}

def gs [...args] { git status -sb ...$args }
def cls [] { clear }

alias ll = ls -l
alias .. = cd ..
alias ... = cd ../..
alias ga = git add
alias gc = git commit
alias gd = git diff
alias gl = git log --oneline -n 20
alias gp = git push
"""

NUSHELL_GREETING = """# Fastfetch greeting
$env.config.show_banner = false
if (which fastfetch | is-not-empty) {
    clear
    let kitty_cfg = ($env.HOME | path join ".config" "fastfetch" "config.jsonc")
    let nokitty_cfg = ($env.HOME | path join ".config" "fastfetch" "config.nokitty.jsonc")
    let is_kitty = (("KITTY_WINDOW_ID" in $env) or (($env.TERM? | default "") == "xterm-kitty"))
    let is_ssh = (("SSH_CONNECTION" in $env) or ("SSH_TTY" in $env))
    if ($is_kitty and ($kitty_cfg | path exists)) {
        if $is_ssh {
            fastfetch -c $kitty_cfg --logo-type kitty
        } else {
            fastfetch -c $kitty_cfg
        }
    } else if ($nokitty_cfg | path exists) {
        fastfetch -c $nokitty_cfg
    } else {
        fastfetch
    }
}
"""

NUSHELL_STARSHIP_ENV = (
    'if (which starship | is-not-empty) { '
    'mkdir ($nu.data-dir | path join "vendor/autoload"); '
    'starship init nu | save -f ($nu.data-dir | path join "vendor/autoload/starship.nu") }'
)


def _install_nushell(ctx, options):
    syntax_theme = options.get("syntax_theme", "on")
    aliases = options.get("aliases", "on")
    greeting = options.get("greeting", "on")
    starship = options.get("starship_line", "on")
    default_sh = options.get("default_shell", "on")
    active_theme = getattr(ctx, "theme", None) or themes.get_theme()

    nu_dir = _nushell_config_dir(ctx)
    parts = [f"# raindrops nushell config ({active_theme['name']})\n"]
    if syntax_theme == "on":
        parts.append(_render_nushell_theme(active_theme))
    if aliases == "on":
        parts.append(NUSHELL_HELPERS)
    if greeting == "on":
        parts.append(NUSHELL_GREETING)

    ctx.write_file(os.path.join(nu_dir, "raindrops.nu"), "\n".join(parts), backup=True)
    cfg_path = os.path.join(nu_dir, "config.nu")
    if ctx.ensure_line(cfg_path, "source raindrops.nu", backup=True):
        ctx.log(f"  ✓ sourced raindrops.nu from {ctx.short_path(cfg_path)}")

    if starship == "on":
        env_path = os.path.join(nu_dir, "env.nu")
        if ctx.ensure_line(env_path, NUSHELL_STARSHIP_ENV, backup=True):
            ctx.log(f"  ✓ wired starship into {ctx.short_path(env_path)}")

    if default_sh == "on" and ctx.os != "windows":
        set_default_shell("nushell", ctx.os, ctx.log, dry_run=ctx.dry_run)

    ctx.log(f"shell (nushell) ready (theme: {active_theme['name']}, aliases: {aliases}, starship: {starship}).")


def install(ctx, options=None):
    options = options or {}
    sh = options.get("shell", _default_shell(ctx.os))
    if sh not in _shells_for_os(ctx.os):
        sh = _default_shell(ctx.os)

    if sh == "fish":
        _install_fish(ctx, options)
    elif sh in ("zsh", "bash"):
        _install_posix(ctx, sh, options)
    elif sh == "nushell":
        _install_nushell(ctx, options)
    elif sh == "powershell":
        _install_powershell(ctx, options)
