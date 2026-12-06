"""Windows PowerShell profile installer."""
import os

from lib import themes

NAME = "powershell"
DESCRIPTION = "PowerShell profile (PSReadLine colors, helper functions, greeting)"
PLATFORMS = {"windows"}

OPTIONS = [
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
        "key": "starship",
        "label": "Starship prompt init",
        "help": "Initialize starship if installed",
        "choices": ["on", "off"],
        "labels": {"on": "on (Invoke-Expression (&starship init powershell))", "off": "off"},
        "default": "on",
    },
]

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


def install(ctx, options=None):
    options = options or {}
    psreadline = options.get("psreadline_theme", "on")
    greeting = options.get("greeting", "on")
    starship = options.get("starship", "on")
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

    ctx.log(f"powershell ready (theme: {active_theme['name']}, greeting: {greeting}, starship: {starship}).")
