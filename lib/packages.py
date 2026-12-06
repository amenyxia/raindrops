"""Missing-binary checks and package manager commands by base distro."""
import shlex
import shutil
import subprocess

BASE_DISTRO_MANAGERS = {
    "arch": "pacman",
    "debian": "apt-get",
    "ubuntu": "apt-get",
    "fedora": "dnf",
    "rhel": "dnf",
    "centos": "dnf",
    "suse": "zypper",
    "opensuse": "zypper",
    "alpine": "apk",
    "void": "xbps-install",
}

PACKAGE_SPECS = {
    "btop": {
        "bin": "btop",
        "pacman": "btop", "apt-get": "btop", "dnf": "btop", "zypper": "btop",
        "apk": "btop", "xbps-install": "btop", "brew": "btop", "pkg": "btop",
    },
    "fastfetch": {
        "bin": "fastfetch",
        "pacman": "fastfetch", "apt-get": "fastfetch", "dnf": "fastfetch", "zypper": "fastfetch",
        "apk": "fastfetch", "xbps-install": "fastfetch", "brew": "fastfetch", "pkg": "fastfetch",
        "winget": "Fastfetch-cli.Fastfetch",
    },
    "fish": {
        "bin": "fish",
        "pacman": "fish", "apt-get": "fish", "dnf": "fish", "zypper": "fish",
        "apk": "fish", "xbps-install": "fish-shell", "brew": "fish", "pkg": "fish",
    },
    "starship": {
        "bin": "starship",
        "pacman": "starship", "apt-get": "starship", "dnf": "starship", "zypper": "starship",
        "apk": "starship", "xbps-install": "starship", "brew": "starship", "pkg": "starship",
        "winget": "Starship.Starship",
    },
    "kitty": {
        "bin": "kitty",
        "pacman": "kitty", "apt-get": "kitty", "dnf": "kitty", "zypper": "kitty",
        "apk": "kitty", "xbps-install": "kitty", "brew_cask": "kitty",
    },
    "alacritty": {
        "bin": "alacritty",
        "pacman": "alacritty", "apt-get": "alacritty", "dnf": "alacritty", "zypper": "alacritty",
        "apk": "alacritty", "xbps-install": "alacritty", "brew_cask": "alacritty",
        "winget": "Alacritty.Alacritty",
    },
    "ghostty": {
        "bin": "ghostty",
        "pacman": "ghostty", "dnf": "ghostty", "zypper": "ghostty",
        "apk": "ghostty", "xbps-install": "ghostty", "brew_cask": "ghostty",
    },
    "wezterm": {
        "bin": "wezterm",
        "pacman": "wezterm", "dnf": "wezterm", "zypper": "wezterm",
        "xbps-install": "wezterm", "brew_cask": "wezterm", "winget": "wez.wezterm",
    },
    "foot": {
        "bin": "foot",
        "pacman": "foot", "apt-get": "foot", "dnf": "foot", "zypper": "foot",
        "apk": "foot", "xbps-install": "foot",
    },
}


def detect_manager(os_name, distro=None, distro_like=None):
    if os_name == "android" and shutil.which("pkg"):
        return "pkg"
    if os_name == "windows" and shutil.which("winget"):
        return "winget"
    if os_name == "macos" and shutil.which("brew"):
        return "brew"

    for family in [distro, *(distro_like or [])]:
        if not family:
            continue
        mgr = BASE_DISTRO_MANAGERS.get(family)
        if mgr and shutil.which(mgr):
            return mgr

    for mgr in ("pacman", "apt-get", "dnf", "zypper", "apk", "xbps-install", "brew"):
        if shutil.which(mgr):
            return mgr
    return None


def resolve_packages_for_selection(selected_tools, opts_by_tool):
    keys = []
    for mod in selected_tools:
        if mod.NAME == "terminal":
            emu = (opts_by_tool.get("terminal") or {}).get("emulator")
            if emu in PACKAGE_SPECS and emu not in keys:
                keys.append(emu)
        elif mod.NAME in PACKAGE_SPECS and mod.NAME not in keys:
            keys.append(mod.NAME)
    return keys


def find_missing(pkg_keys):
    missing = []
    for key in pkg_keys:
        spec = PACKAGE_SPECS.get(key)
        if spec and not shutil.which(spec["bin"]):
            missing.append(key)
    return missing


def build_install_commands(missing_keys, os_name, distro=None, distro_like=None):
    if not missing_keys:
        return None, [], ""

    mgr = detect_manager(os_name, distro=distro, distro_like=distro_like)
    if not mgr:
        return None, [], ""

    cmds = []
    if mgr == "pacman":
        pkgs = [PACKAGE_SPECS[k]["pacman"] for k in missing_keys if "pacman" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "pacman", "-S", "--needed", *pkgs])
    elif mgr == "apt-get":
        pkgs = [PACKAGE_SPECS[k]["apt-get"] for k in missing_keys if "apt-get" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "apt-get", "update"])
            cmds.append(["sudo", "apt-get", "install", "-y", *pkgs])
    elif mgr == "dnf":
        pkgs = [PACKAGE_SPECS[k]["dnf"] for k in missing_keys if "dnf" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "dnf", "install", "-y", *pkgs])
    elif mgr == "zypper":
        pkgs = [PACKAGE_SPECS[k]["zypper"] for k in missing_keys if "zypper" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "zypper", "install", "-y", *pkgs])
    elif mgr == "apk":
        pkgs = [PACKAGE_SPECS[k]["apk"] for k in missing_keys if "apk" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "apk", "add", *pkgs])
    elif mgr == "xbps-install":
        pkgs = [PACKAGE_SPECS[k]["xbps-install"] for k in missing_keys if "xbps-install" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["sudo", "xbps-install", "-Sy", *pkgs])
    elif mgr == "pkg":
        pkgs = [PACKAGE_SPECS[k]["pkg"] for k in missing_keys if "pkg" in PACKAGE_SPECS[k]]
        if pkgs:
            cmds.append(["pkg", "install", "-y", *pkgs])
    elif mgr == "brew":
        formulae = [PACKAGE_SPECS[k]["brew"] for k in missing_keys if "brew" in PACKAGE_SPECS[k]]
        casks = [PACKAGE_SPECS[k]["brew_cask"] for k in missing_keys if "brew_cask" in PACKAGE_SPECS[k]]
        if formulae:
            cmds.append(["brew", "install", *formulae])
        if casks:
            cmds.append(["brew", "install", "--cask", *casks])
    elif mgr == "winget":
        for k in missing_keys:
            pkg_id = PACKAGE_SPECS[k].get("winget")
            if pkg_id:
                cmds.append([
                    "winget", "install", "--id", pkg_id, "-e",
                    "--accept-package-agreements", "--accept-source-agreements",
                ])

    display = " && ".join(" ".join(shlex.quote(p) for p in cmd) for cmd in cmds)
    return mgr, cmds, display


def run_install_commands(cmds):
    for cmd in cmds:
        print(f"\n$ {' '.join(cmd)}")
        res = subprocess.run(cmd)
        if res.returncode != 0:
            print(f"raindrops: command exited with code {res.returncode}")
            return False
    return True
