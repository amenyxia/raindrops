"""OS detection, filesystem context, and tool discovery."""
import importlib.util
import os
import shutil
import sys
import time

from lib import fonts, themes

OS_LABELS = {
    "linux": "Linux",
    "macos": "macOS",
    "android": "Android (Termux)",
    "windows": "Windows",
}


def detect_os():
    p = sys.platform
    if p == "darwin":
        return "macos"
    if p.startswith("win") or os.environ.get("OS") == "Windows_NT":
        return "windows"
    prefix = os.environ.get("PREFIX", "")
    if os.environ.get("TERMUX_VERSION") or "com.termux" in prefix:
        return "android"
    return "linux"


def detect_distro(os_name=None):
    """Return (distro_id, base_distros) parsed from /etc/os-release."""
    os_name = os_name or detect_os()
    if os_name in ("macos", "windows", "android"):
        return os_name, []

    distro_id = "linux"
    id_like = []
    for path in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.startswith("ID="):
                        val = line.split("=", 1)[1].strip().strip("\"'").lower()
                        if val:
                            distro_id = val
                    elif line.startswith("ID_LIKE="):
                        val = line.split("=", 1)[1].strip().strip("\"'").lower()
                        id_like = [tok for tok in val.split() if tok]
            break
        except OSError:
            continue
    return distro_id, id_like


class Ctx:
    """Shared context passed into each tool's install(ctx, options)."""

    def __init__(self, repo, dry_run=False, buffered=False, theme_id=None, font_id=None):
        self.repo = repo
        self.os = detect_os()
        self.distro, self.distro_like = detect_distro(self.os)
        self.home = os.path.expanduser("~")
        if self.os == "windows":
            self.config_dir = os.path.join(self.home, ".config")
        else:
            self.config_dir = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
                self.home, ".config"
            )
        self.dry_run = dry_run
        self.buffered = buffered
        self.theme = themes.get_theme(theme_id)
        self.font = fonts.get_font(font_id)
        self._backup_ts = time.strftime("%Y%m%d_%H%M%S")
        self.logs = []
        self.on_log = None

    def set_theme(self, theme_id):
        self.theme = themes.get_theme(theme_id)

    def set_font(self, font_id):
        self.font = fonts.get_font(font_id)

    def log(self, msg):
        self.logs.append(msg)
        if self.on_log is not None:
            self.on_log(msg)
        if not self.buffered:
            print(msg)

    def clear_logs(self):
        self.logs = []

    def short_path(self, path):
        if path.startswith(self.home):
            return "~" + path[len(self.home):]
        return path

    def backup(self, path):
        if not os.path.exists(path):
            return None
        backup_root = os.path.join(self.config_dir, ".raindrops-backups", self._backup_ts)
        try:
            rel = os.path.relpath(path, self.home)
            if rel.startswith(".."):
                rel = os.path.basename(path)
        except ValueError:
            rel = os.path.basename(path)
        bak = os.path.join(backup_root, rel)
        if self.dry_run:
            self.log(f"  ↺ [dry-run] would back up {self.short_path(path)}")
            return bak
        os.makedirs(os.path.dirname(bak), exist_ok=True)
        shutil.copy2(path, bak)
        self.log(f"  ↺ backed up -> {self.short_path(bak)}")
        return bak

    def write_file(self, dest, content, backup=True):
        if backup:
            self.backup(dest)
        if self.dry_run:
            self.log(f"  ✓ [dry-run] would write {self.short_path(dest)}")
            return
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
        self.log(f"  ✓ wrote {self.short_path(dest)}")

    def copy_file(self, src, dest, backup=True):
        if backup:
            self.backup(dest)
        if self.dry_run:
            self.log(f"  ✓ [dry-run] would copy -> {self.short_path(dest)}")
            return
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(src, dest)
        self.log(f"  ✓ installed {self.short_path(dest)}")

    def ensure_line(self, dest, line, backup=False):
        existing = []
        if os.path.exists(dest):
            with open(dest, encoding="utf-8") as f:
                existing = f.read().splitlines()
        if line in existing:
            return False
        if backup and os.path.exists(dest):
            self.backup(dest)
        if self.dry_run:
            self.log(f"  ✓ [dry-run] would append line to {self.short_path(dest)}")
            return True
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "a", encoding="utf-8", newline="\n") as f:
            if existing and existing[-1] != "":
                f.write("\n")
            f.write(line + "\n")
        self.log(f"  ✓ updated {self.short_path(dest)}")
        return True

    def is_supported(self, mod):
        platforms = getattr(mod, "PLATFORMS", None)
        return True if not platforms else (self.os in platforms)


def discover_tools(repo):
    """Load all .config/<tool>/install.py modules."""
    tools = []
    cfg_root = os.path.join(repo, ".config")
    if not os.path.isdir(cfg_root):
        return tools
    for name in sorted(os.listdir(cfg_root)):
        inst = os.path.join(cfg_root, name, "install.py")
        if not os.path.isfile(inst):
            continue
        mod_name = f"raindrops_tool_{name}"
        spec = importlib.util.spec_from_file_location(mod_name, inst)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[mod_name] = mod
        spec.loader.exec_module(mod)
        if hasattr(mod, "install") and hasattr(mod, "NAME"):
            tools.append(mod)
    return tools


def get_tool_options(mod, ctx, current_opts=None):
    if hasattr(mod, "get_options"):
        return mod.get_options(ctx, current_opts)
    return list(getattr(mod, "OPTIONS", []))


def default_options(mod, ctx):
    opts = {}
    for group in get_tool_options(mod, ctx):
        by_os = group.get("default_by_os", {})
        val = by_os.get(ctx.os, group.get("default"))
        opts[group["key"]] = list(val) if isinstance(val, list) else val
    return opts
