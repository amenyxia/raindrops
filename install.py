#!/usr/bin/env python3
"""raindrops dotfiles installer entrypoint."""
import argparse
import os
import shutil
import sys

REPO = os.path.dirname(os.path.abspath(__file__))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from lib import context, fonts, packages, prompts, themes, tui  # noqa: E402


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="raindrops", description="raindrops dotfiles installer")
    parser.add_argument(
        "targets",
        nargs="*",
        help="Tool name(s) to install with defaults, or 'all' for all supported tools.",
    )
    parser.add_argument(
        "-t", "--theme",
        choices=[t["id"] for t in themes.THEMES],
        default=themes.DEFAULT_THEME_ID,
        help=f"Color theme (default: {themes.DEFAULT_THEME_ID}).",
    )
    parser.add_argument(
        "-f", "--font",
        choices=[f["id"] for f in fonts.FONTS],
        default=fonts.DEFAULT_FONT_ID,
        help=f"Monospace Nerd Font (default: {fonts.DEFAULT_FONT_ID}).",
    )
    parser.add_argument(
        "--install-packages",
        action="store_true",
        help="Install missing system packages for selected tools (CLI mode).",
    )
    parser.add_argument("-l", "--list", action="store_true", help="List available tools, themes, and fonts.")
    parser.add_argument("-n", "--dry-run", action="store_true", help="Preview changes without modifying files.")
    parser.add_argument("--no-tui", action="store_true", help="Use plain-text prompts instead of the TUI.")
    parser.add_argument("--cache", action="store_true", help="Keep TUI deps cached across runs (handled by bootstrap).")
    parser.add_argument("--cleanup", action="store_true", help="Remove cached raindrops TUI deps.")
    parser.add_argument("--cleanup-backups", action="store_true", help="Remove saved config backups (~/.config/.raindrops-backups).")
    return parser.parse_args(argv)


def _dir_size(path):
    total = 0
    for root, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def _fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{n} B"
        n /= 1024.0
    return f"{n:.1f} GB"


def _run_cleanup(ctx, clean_cache, clean_backups):
    targets = []
    if clean_cache:
        if ctx.os == "windows":
            base = os.environ.get("LOCALAPPDATA") or os.path.join(ctx.home, "AppData", "Local")
            targets.append(("cache", os.path.join(base, "raindrops")))
        else:
            cache_base = os.environ.get("XDG_CACHE_HOME") or os.path.join(ctx.home, ".cache")
            targets.append(("cache", os.path.join(cache_base, "raindrops")))
    if clean_backups:
        targets.append(("backups", os.path.join(ctx.config_dir, ".raindrops-backups")))

    removed_any = False
    for label, path in targets:
        if not os.path.exists(path):
            print(f"raindrops: no {label} found at {ctx.short_path(path)}")
            continue
        size = _fmt_bytes(_dir_size(path))
        if ctx.dry_run:
            print(f"  [dry-run] would remove {ctx.short_path(path)} ({size})")
        else:
            shutil.rmtree(path, ignore_errors=True)
            print(f"  ✓ removed {ctx.short_path(path)} ({size})")
        removed_any = True
    return 0 if removed_any or True else 0


def _print_list(ctx, tools):
    os_label = context.OS_LABELS.get(ctx.os, ctx.os)
    print(f"tools ({os_label}, distro: {ctx.distro}):")
    for mod in tools:
        if ctx.is_supported(mod):
            print(f"  - {mod.NAME:12s} {getattr(mod, 'DESCRIPTION', '')}")

    print("\nthemes (--theme <id>):")
    for t in themes.THEMES:
        star = "*" if t["id"] == themes.DEFAULT_THEME_ID else " "
        print(f"  {star} {t['id']:18s} {t['name']} ({t['description']})")

    installed = fonts.detect_installed_fonts()
    print("\nfonts (--font <id>):")
    for f in fonts.FONTS:
        star = "*" if f["id"] == fonts.DEFAULT_FONT_ID else " "
        inst = " [installed]" if f["id"] in installed else ""
        print(f"  {star} {f['id']:18s} {f['name']}{inst}")


def _run_cli_targets(ctx, tools, targets, install_pkgs):
    tool_map = {m.NAME: m for m in tools}
    if "all" in targets:
        chosen = [m for m in tools if ctx.is_supported(m)]
    else:
        unknown = [t for t in targets if t not in tool_map]
        if unknown:
            valid = ", ".join(tool_map.keys())
            print(f"raindrops: unknown tool(s): {', '.join(unknown)}\navailable: {valid}, all", file=sys.stderr)
            return 2
        chosen = [tool_map[t] for t in targets]

    ctx.log(f"theme: {ctx.theme['name']} | font: {ctx.font['name']}")
    opts_by_tool = {}
    for mod in chosen:
        opts = context.default_options(mod, ctx)
        opts_by_tool[mod.NAME] = opts
        ctx.log(f"-- {mod.NAME} --")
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
            if install_pkgs and not ctx.dry_run:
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

    print("\ndry-run complete (no files were modified)." if ctx.dry_run else "\ndone. Open a new shell to apply.")
    return 0


def main(argv=None):
    args = parse_args(argv if argv is not None else sys.argv[1:])
    ctx = context.Ctx(repo=REPO, dry_run=args.dry_run, theme_id=args.theme, font_id=args.font)

    if args.cleanup or args.cleanup_backups:
        return _run_cleanup(ctx, args.cleanup, args.cleanup_backups)

    tools = context.discover_tools(REPO)

    if args.list:
        _print_list(ctx, tools)
        return 0

    if args.targets:
        return _run_cli_targets(ctx, tools, args.targets, args.install_packages)

    if not args.no_tui and tui.HAVE_TEXTUAL and tui.is_tty():
        tui.run_textual(ctx, tools)
    else:
        ran = prompts.run_prompters(ctx, tools)
        if ran:
            print("\ndry-run complete (no files were modified)." if ctx.dry_run else "\ndone. Open a new shell to apply.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
