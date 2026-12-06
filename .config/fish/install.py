"""fish installer."""
import os
import re

from lib import themes

NAME = "fish"
DESCRIPTION = "fish config.fish, functions, abbreviations, and syntax colors"
PLATFORMS = {"linux", "macos", "android"}

FUNCS = [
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

FUNC_LABELS = {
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

OPTIONS = [
    {
        "key": "functions",
        "label": "Functions to install",
        "help": "Installed as separate files in ~/.config/fish/functions/",
        "choices": FUNCS,
        "labels": FUNC_LABELS,
        "multi": True,
        "default": list(FUNCS),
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
]


def _strip_block(text, name):
    return re.sub(rf"\n?[ \t]*# --- {name}_START ---.*?# --- {name}_END ---\n?", "\n", text, flags=re.DOTALL)


def _remove_markers(text, name):
    text = re.sub(rf"[ \t]*# --- {name}_START ---\n?", "", text)
    return re.sub(rf"[ \t]*# --- {name}_END ---\n?", "", text)


def install(ctx, options=None):
    options = options or {}
    chosen = options.get("functions", list(FUNCS))
    abbrevs = options.get("abbreviations", "on")
    starship = options.get("starship_line", "on")
    syntax_theme = options.get("syntax_theme", "on")

    src_dir = os.path.join(ctx.repo, ".config", "fish")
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

    ctx.log(f"fish ready ({len(chosen)} function(s), abbreviations: {abbrevs}, starship: {starship}).")
