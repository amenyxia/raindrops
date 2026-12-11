<#
.SYNOPSIS
    raindrops bootstrap for Windows PowerShell

.DESCRIPTION
    Remote:
        irm https://raw.githubusercontent.com/amenyxia/raindrops/master/install.ps1 | iex

    Local:
        .\install.ps1
        .\install.ps1 all
        .\install.ps1 starship fastfetch --dry-run
        .\install.ps1 --cleanup
#>

param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$InstallerArgs = @()
)

$ErrorActionPreference = "Stop"

$RepoUrl = if ($env:REPO_URL) { $env:REPO_URL } else { "https://github.com/amenyxia/raindrops" }
$ZipUrl  = if ($env:RAINDROPS_ZIP_URL) { $env:RAINDROPS_ZIP_URL } else { "$RepoUrl/archive/refs/heads/master.zip" }
$CacheRoot = Join-Path ($env:LOCALAPPDATA) "raindrops"

function Find-Python {
    foreach ($cmd in @("python", "python3")) {
        $found = Get-Command $cmd -ErrorAction SilentlyContinue
        if ($found) {
            try {
                & $found.Source -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" 2>$null
                if ($LASTEXITCODE -eq 0) {
                    return @{ Exe = $found.Source; Prefix = @() }
                }
            } catch {}
        }
    }
    $pyLauncher = Get-Command "py" -ErrorAction SilentlyContinue
    if ($pyLauncher) {
        try {
            & $pyLauncher.Source -3 -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) {
                return @{ Exe = $pyLauncher.Source; Prefix = @("-3") }
            }
        } catch {}
    }
    return $null
}

$py = Find-Python
if (-not $py) {
    Write-Error "raindrops: Python 3.8+ not found. Install it with 'winget install Python.Python.3.12' and re-run."
    if ($PSScriptRoot) { exit 1 } else { return }
}

$tmpRoot = $null
try {
    $wantTui = $true
    $useCache = $false
    $skipNext = $false
    foreach ($a in $InstallerArgs) {
        if ($skipNext) {
            $skipNext = $false
            continue
        }
        if ($a -in @("--no-tui", "-h", "--help", "-l", "--list", "--cleanup", "--cleanup-backups")) {
            $wantTui = $false
        } elseif ($a -eq "--cache") {
            $useCache = $true
        } elseif ($a -in @("-t", "--theme", "-f", "--font")) {
            $skipNext = $true
        } elseif ($a -like "--theme=*" -or $a -like "--font=*" -or $a -in @("-n", "--dry-run", "--install-packages")) {
            continue
        } elseif (-not $a.StartsWith("-")) {
            $wantTui = $false
        }
    }

    $scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { "" }
    if ($scriptDir -and (Test-Path (Join-Path $scriptDir "install.py")) -and (Test-Path (Join-Path $scriptDir ".config"))) {
        $repoDir = $scriptDir
    } else {
        $tmpRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("raindrops-" + [System.Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $tmpRoot -Force | Out-Null
        $repoDir = Join-Path $tmpRoot "repo"

        $git = Get-Command "git" -ErrorAction SilentlyContinue
        if ($git) {
            Write-Host "raindrops: fetching repo..."
            & $git.Source clone --depth 1 --filter=blob:none --sparse $RepoUrl $repoDir 2>$null | Out-Null
            if ($LASTEXITCODE -eq 0) {
                & $git.Source -C $repoDir sparse-checkout set --no-cone "/*" "!/assets" 2>$null | Out-Null
            }
            if ($LASTEXITCODE -ne 0) {
                Remove-Item -Path $repoDir -Recurse -Force -ErrorAction SilentlyContinue
                & $git.Source clone --depth 1 $RepoUrl $repoDir 2>$null | Out-Null
                if ($LASTEXITCODE -ne 0) { throw "Failed to clone $RepoUrl" }
            }
        } else {
            Write-Host "raindrops: downloading archive from $ZipUrl..."
            $zipPath = Join-Path $tmpRoot "raindrops.zip"
            Invoke-WebRequest -Uri $ZipUrl -OutFile $zipPath -UseBasicParsing
            Expand-Archive -Path $zipPath -DestinationPath $tmpRoot -Force
            $extracted = Get-ChildItem -Path $tmpRoot -Directory | Where-Object { $_.Name -like "raindrops-*" } | Select-Object -First 1
            if (-not $extracted) { throw "Could not locate extracted raindrops folder." }
            $repoDir = $extracted.FullName
        }
    }

    $runExe = $py.Exe
    $runPrefix = @($py.Prefix)

    if ($wantTui) {
        $cachedDeps = Join-Path $CacheRoot "deps"
        & $py.Exe @($py.Prefix + @("-c", "import textual")) 2>$null
        if ($LASTEXITCODE -eq 0) {
            # already installed in system Python
        } elseif ($useCache -and (Test-Path $cachedDeps)) {
            $env:PYTHONPATH = if ($env:PYTHONPATH) { "$cachedDeps;$($env:PYTHONPATH)" } else { $cachedDeps }
            & $py.Exe @($py.Prefix + @("-c", "import textual")) 2>$null
        }
        if ($LASTEXITCODE -ne 0) {
            if ($useCache) {
                New-Item -ItemType Directory -Path $CacheRoot -Force | Out-Null
                $depsDir = $cachedDeps
                Write-Host "raindrops: setting up TUI deps (cached at $CacheRoot; run --cleanup to remove)..."
            } else {
                if (-not $tmpRoot) {
                    $tmpRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("raindrops-" + [System.Guid]::NewGuid().ToString("N"))
                    New-Item -ItemType Directory -Path $tmpRoot -Force | Out-Null
                }
                $depsDir = Join-Path $tmpRoot "deps"
                Write-Host "raindrops: setting up temporary TUI deps..."
            }
            try {
                & $py.Exe @($py.Prefix + @("-m", "pip", "install", "--quiet", "--disable-pip-version-check", "--no-compile", "--only-binary=:all:", "--target", $depsDir, "textual")) 2>$null | Out-Null
                if ($LASTEXITCODE -eq 0) {
                    $env:PYTHONPATH = if ($env:PYTHONPATH) { "$depsDir;$($env:PYTHONPATH)" } else { $depsDir }
                } else {
                    Write-Warning "raindrops: Textual unavailable, falling back to plain-text prompts."
                }
            } catch {
                Write-Warning "raindrops: Textual unavailable, falling back to plain-text prompts."
            }
        }
    }

    $installPy = Join-Path $repoDir "install.py"
    & $runExe @($runPrefix + @($installPy) + $InstallerArgs)
    if ($PSScriptRoot) { exit $LASTEXITCODE }
} finally {
    if ($tmpRoot -and (Test-Path $tmpRoot)) {
        Remove-Item -Path $tmpRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
