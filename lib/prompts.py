"""Plain-text interactive prompts used when Textual is unavailable or --no-tui is set."""
from lib import context, fonts, packages, themes


def ask(prompt, default=""):
    try:
        value = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return str(default)
    return value if value else str(default)


def pick(prompt, choices, default=1, labels=None):
    labels = labels or {}
    for i, choice in enumerate(choices, 1):
        marker = "*" if i == default else " "
        print(f"  {marker}{i}) {labels.get(choice, choice)}")
    raw = ask(f"{prompt} [1-{len(choices)}] (default {default}): ", default)
    idx = int(raw) if raw.isdigit() and 1 <= int(raw) <= len(choices) else default
    return choices[idx - 1], idx


def pick_multi(prompt, choices, default=None, labels=None):
    labels = labels or {}
    default_list = list(choices) if default is None else list(default)
    for i, choice in enumerate(choices, 1):
        mark = "x" if choice in default_list else " "
        print(f"  [{mark}] {i}) {labels.get(choice, choice)}")
    default_hint = (
        "all" if len(default_list) == len(choices) else
        "none" if not default_list else
        " ".join(str(choices.index(c) + 1) for c in default_list if c in choices)
    )
    raw = ask(
        f"{prompt} (numbers, 'all', 'none'; default: {default_hint}): ",
        default_hint,
    ).lower()
    if raw == "all":
        return list(choices)
    if raw == "none":
        return []
    picked = []
    for tok in raw.replace(",", " ").split():
        if tok.isdigit() and 1 <= int(tok) <= len(choices):
            val = choices[int(tok) - 1]
            if val not in picked:
                picked.append(val)
    return picked if picked else list(default_list)


def _collect_tool_options(mod, ctx):
    if hasattr(mod, "collect_options"):
        return mod.collect_options(ctx)
    opts = context.default_options(mod, ctx)
    if not context.get_tool_options(mod, ctx, opts):
        return opts

    print(f"\n-- {mod.NAME} options --")
    seen = set()
    while True:
        spec = context.get_tool_options(mod, ctx, opts)
        group = next((g for g in spec if g["key"] not in seen), None)
        if group is None:
            break
        key = group["key"]
        seen.add(key)
        label = group.get("label", key)
        choices = list(group["choices"])
        labels = group.get("labels", {})
        print(f"\n{label}")
        if group.get("help"):
            print(f"  {group['help']}")
        if group.get("multi"):
            default = opts.get(key, group.get("default", list(choices)))
            opts[key] = pick_multi(label, choices, default=default, labels=labels)
        else:
            default_val = opts.get(key, group.get("default", choices[0]))
            default_idx = (choices.index(default_val) + 1) if default_val in choices else 1
            chosen, _ = pick(label, choices, default=default_idx, labels=labels)
            opts[key] = chosen
    return opts


def run_prompters(ctx, tools):
    os_label = context.OS_LABELS.get(ctx.os, ctx.os)
    print(f"\nraindrops [{os_label}]")
    if ctx.dry_run:
        print("  (dry-run mode, no files will be modified)")

    print("\nColor theme:")
    theme_ids = [t["id"] for t in themes.THEMES]
    theme_labels = {t["id"]: f"{t['name']}: {t['description']}" for t in themes.THEMES}
    default_t = theme_ids.index(ctx.theme["id"]) + 1 if ctx.theme["id"] in theme_ids else 1
    chosen_theme, _ = pick("theme", theme_ids, default=default_t, labels=theme_labels)
    ctx.set_theme(chosen_theme)

    installed_fonts = fonts.detect_installed_fonts()
    print("\nNerd Font:")
    font_ids = [f["id"] for f in fonts.FONTS]
    font_labels = {
        f["id"]: f"{f['name']}" + (" [installed]" if f["id"] in installed_fonts else "")
        for f in fonts.FONTS
    }
    default_f = font_ids.index(ctx.font["id"]) + 1 if ctx.font["id"] in font_ids else 1
    chosen_font, _ = pick("font", font_ids, default=default_f, labels=font_labels)
    ctx.set_font(chosen_font)

    visible = [m for m in tools if ctx.is_supported(m)]
    print(f"\nConfigs to install (theme: {ctx.theme['name']}, font: {ctx.font['name']}):")
    for i, mod in enumerate(visible, 1):
        print(f"  {i}) {mod.NAME}: {getattr(mod, 'DESCRIPTION', '')}")
    all_i = len(visible) + 1
    print(f"  {all_i}) all")
    raw = ask(f"\nchoose numbers (e.g. '1 3'), '{all_i}' for all, or '0' to cancel: ", all_i)
    if raw == "0":
        print("cancelled.")
        return False

    chosen = []
    tokens = raw.replace(",", " ").split()
    if str(all_i) in tokens or "all" in [t.lower() for t in tokens]:
        chosen = list(visible)
    else:
        for tok in tokens:
            if tok.isdigit() and 1 <= int(tok) <= len(visible):
                mod = visible[int(tok) - 1]
                if mod not in chosen:
                    chosen.append(mod)

    if not chosen:
        print("nothing selected.")
        return False

    opts_by_tool = {}
    for mod in chosen:
        opts = _collect_tool_options(mod, ctx)
        opts_by_tool[mod.NAME] = opts
        print()
        mod.install(ctx, opts)

    pkg_keys = packages.resolve_packages_for_selection(chosen, opts_by_tool)
    missing = packages.find_missing(pkg_keys)
    if missing:
        _, cmds, display = packages.build_install_commands(
            missing, ctx.os, distro=ctx.distro, distro_like=ctx.distro_like
        )
        print(f"\nMissing program(s): {', '.join(missing)}")
        if display:
            print(f"  install command: {display}")
            if not ctx.dry_run:
                ans = ask("Install missing package(s) now? [y/N]: ", "n").lower()
                if ans in ("y", "yes"):
                    packages.run_install_commands(
                        cmds,
                        missing_keys=missing,
                        os_name=ctx.os,
                        distro=ctx.distro,
                        distro_like=ctx.distro_like,
                    )
                    shell_mod = next((m for m in chosen if m.NAME == "shell"), None)
                    shell_opts = opts_by_tool.get("shell") or {}
                    if shell_mod and shell_opts.get("default_shell") == "on" and hasattr(shell_mod, "set_default_shell"):
                        shell_mod.set_default_shell(shell_opts.get("shell", "fish"), ctx.os, print, dry_run=ctx.dry_run)
    return True
