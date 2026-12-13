"""starship prompt installer."""
import os
import re

NAME = "starship"
DESCRIPTION = "Starship prompt (default / minimal / mobile profiles + optional shell init)"
PLATFORMS = {"linux", "macos", "android", "windows"}

WIRE_LABELS = {
    "auto": "auto (let the shell section handle starship init)",
    "none": "none (write starship.toml only, no shell hook)",
    "fish": "fish (append starship init to ~/.config/fish/config.fish)",
    "zsh": "zsh (append starship init to ~/.zshrc)",
    "bash": "bash (append starship init to ~/.bashrc)",
    "nushell": "nushell (append starship autoload to nushell env.nu)",
    "powershell": "powershell (append starship init to PowerShell profile)",
}


def get_options(ctx, current_opts=None):
    wire_choices = (
        ["auto", "powershell", "nushell", "none"]
        if ctx.os == "windows"
        else ["auto", "fish", "zsh", "bash", "nushell", "none"]
    )
    return [
        {
            "key": "profile",
            "label": "Profile",
            "help": "default = full bar; minimal = compact single line; mobile = narrow screen (no battery/fill)",
            "choices": ["default", "minimal", "mobile"],
            "labels": {
                "default": "default (full powerline bar)",
                "minimal": "minimal (OS, directory, git, prompt)",
                "mobile": "mobile (compact for Termux / narrow screens)",
            },
            "default": "default",
            "default_by_os": {"android": "mobile"},
        },
        {
            "key": "wire_shell",
            "label": "Shell integration",
            "help": "auto lets the shell section handle init; pick a shell for standalone wiring, or none to skip",
            "choices": wire_choices,
            "labels": {c: WIRE_LABELS[c] for c in wire_choices},
            "default": "auto",
        },
    ]

PROFILE_FORMATS = {
    "minimal": (
        'format = """\n'
        "[░▒▓](#a3aed2)\\\n"
        "[ $os](bg:#a3aed2 fg:#090c0c)\\\n"
        "[](bg:#769ff0 fg:#a3aed2)\\\n"
        "$directory\\\n"
        "[](fg:#769ff0 bg:#394260)\\\n"
        "$git_branch$git_status\\\n"
        "[](fg:#394260) \\\n"
        '$status$character"""'
    ),
    "mobile": (
        'format = """\n'
        "[░▒▓](#a3aed2)\\\n"
        "[ $os](bg:#a3aed2 fg:#090c0c)\\\n"
        "[](bg:#769ff0 fg:#a3aed2)\\\n"
        "$directory\\\n"
        "[](fg:#769ff0 bg:#394260)\\\n"
        "$git_branch$git_status\\\n"
        "[](fg:#394260 bg:#1d2230)\\\n"
        "$time\\\n"
        "[](fg:#1d2230)\\n\\\n"
        '$status$character"""'
    ),
}


def _apply_profile(toml_text, profile):
    if profile not in PROFILE_FORMATS:
        return toml_text
    updated = re.sub(
        r'^format\s*=\s*""".*?"""',
        lambda _: PROFILE_FORMATS[profile],
        toml_text,
        count=1,
        flags=re.MULTILINE | re.DOTALL,
    )
    if profile == "mobile":
        updated = re.sub(r"(?m)^(truncation_length\s*=\s*)\d+", r"\g<1>2", updated, count=1)
        updated = re.sub(r"(?ms)(\[battery\]\n)disabled\s*=\s*false", r"\1disabled = true", updated, count=1)
    return updated


def _apply_theme(toml_text, theme):
    if not theme or theme.get("id") == "raindrops":
        return toml_text

    text = re.sub(
        r"fg:#769ff0(\s+bg:#(?:394260|212736|1d2230))",
        lambda m: f"fg:{theme['ss_fg']}{m.group(1)}",
        toml_text,
        flags=re.IGNORECASE,
    )
    palette_map = {
        "#a3aed2": theme["ss_cap"],
        "#090c0c": theme["ss_cap_fg"],
        "#769ff0": theme["ss_dir"],
        "#e3e5e5": theme["ss_dir_fg"],
        "#394260": theme["ss_git"],
        "#212736": theme["ss_lang"],
        "#1d2230": theme["ss_time"],
        "#f7768b": theme["ss_err"],
    }
    pattern = re.compile("|".join(re.escape(k) for k in palette_map), re.IGNORECASE)
    return pattern.sub(lambda m: palette_map[m.group(0).lower()], text)


def _wire_powershell(ctx):
    line = "Invoke-Expression (&starship init powershell)"
    targets = [os.path.join(ctx.home, "Documents", "PowerShell", "Microsoft.PowerShell_profile.ps1")]
    ps5_dir = os.path.join(ctx.home, "Documents", "WindowsPowerShell")
    if os.path.isdir(ps5_dir):
        targets.append(os.path.join(ps5_dir, "Microsoft.PowerShell_profile.ps1"))
    for prof in targets:
        if ctx.ensure_line(prof, line, backup=True):
            ctx.log(f"  ✓ wired starship into {ctx.short_path(prof)}")


def _wire_fish(ctx):
    cfg = os.path.join(ctx.config_dir, "fish", "config.fish")
    line = "if status is-interactive; and type -q starship; starship init fish | source; end"
    if ctx.ensure_line(cfg, line, backup=True):
        ctx.log(f"  ✓ wired starship into {ctx.short_path(cfg)}")


def _wire_nushell(ctx):
    if ctx.os == "windows":
        base = os.environ.get("APPDATA") or os.path.join(ctx.home, "AppData", "Roaming")
        nu_dir = os.path.join(base, "nushell")
    elif ctx.os == "macos" and not os.environ.get("XDG_CONFIG_HOME"):
        nu_dir = os.path.join(ctx.home, "Library", "Application Support", "nushell")
    else:
        nu_dir = os.path.join(ctx.config_dir, "nushell")
    env_path = os.path.join(nu_dir, "env.nu")
    line = (
        'if (which starship | is-not-empty) { '
        'mkdir ($nu.data-dir | path join "vendor/autoload"); '
        'starship init nu | save -f ($nu.data-dir | path join "vendor/autoload/starship.nu") }'
    )
    if ctx.ensure_line(env_path, line, backup=True):
        ctx.log(f"  ✓ wired starship into {ctx.short_path(env_path)}")


def _wire_posix_shell(ctx, shell):
    rc, line = (
        (os.path.join(ctx.home, ".bashrc"), 'eval "$(starship init bash)"')
        if shell == "bash"
        else (os.path.join(ctx.home, ".zshrc"), 'eval "$(starship init zsh)"')
    )
    if ctx.ensure_line(rc, line, backup=True):
        ctx.log(f"  ✓ wired starship into {ctx.short_path(rc)}")


def install(ctx, options=None):
    options = options or {}
    default_prof = "mobile" if ctx.os == "android" else "default"
    profile = options.get("profile", default_prof)
    wire_shell = options.get("wire_shell", "auto")

    src = os.path.join(ctx.repo, ".config", "starship", "starship.toml")
    dest = os.path.join(ctx.config_dir, "starship.toml")

    with open(src, encoding="utf-8") as f:
        content = f.read()

    content = _apply_profile(content, profile)
    content = _apply_theme(content, getattr(ctx, "theme", None))
    ctx.write_file(dest, content, backup=True)

    if wire_shell == "fish":
        _wire_fish(ctx)
    elif wire_shell in ("bash", "zsh"):
        _wire_posix_shell(ctx, wire_shell)
    elif wire_shell == "nushell":
        _wire_nushell(ctx)
    elif wire_shell == "powershell":
        _wire_powershell(ctx)

    theme_name = ctx.theme["name"] if getattr(ctx, "theme", None) else "Raindrops Blue"
    ctx.log(f"starship ready (theme: {theme_name}, profile: {profile}, shell: {wire_shell}).")
