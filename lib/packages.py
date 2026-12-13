"""Missing-binary checks and package manager commands by base distro."""
import os
import shlex
import shutil
import subprocess

# Base distro (and common derivative IDs) -> preferred package managers in order.
BASE_DISTRO_MANAGERS = {
    # Arch family
    "arch": ("pacman",),
    "archlinux": ("pacman",),
    "archarm": ("pacman",),
    "cachyos": ("pacman",),
    "manjaro": ("pacman",),
    "endeavouros": ("pacman",),
    "garuda": ("pacman",),
    "artix": ("pacman",),
    "steamos": ("pacman",),
    "arcolinux": ("pacman",),
    "blackarch": ("pacman",),
    # Debian / Ubuntu family
    "debian": ("apt-get",),
    "ubuntu": ("apt-get",),
    "linuxmint": ("apt-get",),
    "pop": ("apt-get",),
    "elementary": ("apt-get",),
    "zorin": ("apt-get",),
    "kali": ("apt-get",),
    "raspbian": ("apt-get",),
    "mx": ("apt-get",),
    "parrot": ("apt-get",),
    "armbian": ("apt-get",),
    "dietpi": ("apt-get",),
    "devuan": ("apt-get",),
    "deepin": ("apt-get",),
    "peppermint": ("apt-get",),
    "kubuntu": ("apt-get",),
    "lubuntu": ("apt-get",),
    "xubuntu": ("apt-get",),
    "neon": ("apt-get",),
    "antix": ("apt-get",),
    "tails": ("apt-get",),
    # Red Hat / Fedora family (dnf preferred, yum fallback for older/minimal RHEL & Alma/Rocky/CentOS)
    "fedora": ("dnf", "yum"),
    "nobara": ("dnf", "yum"),
    "bazzite": ("dnf", "yum"),
    "rhel": ("dnf", "yum"),
    "almalinux": ("dnf", "yum"),
    "rocky": ("dnf", "yum"),
    "centos": ("dnf", "yum"),
    "ol": ("dnf", "yum"),
    "amzn": ("dnf", "yum"),
    "cloudlinux": ("dnf", "yum"),
    "eurolinux": ("dnf", "yum"),
    "scientific": ("dnf", "yum"),
    "azurelinux": ("tdnf", "dnf", "yum"),
    "mariner": ("tdnf", "dnf", "yum"),
    "photon": ("tdnf",),
    # SUSE family
    "suse": ("zypper",),
    "opensuse": ("zypper",),
    "opensuse-tumbleweed": ("zypper",),
    "opensuse-leap": ("zypper",),
    "opensuse-microos": ("zypper",),
    "sles": ("zypper",),
    "sled": ("zypper",),
    # Alpine / apk family
    "alpine": ("apk",),
    "postmarketos": ("apk",),
    "chimera": ("apk",),
    # Independent Linux distros
    "void": ("xbps-install",),
    "gentoo": ("emerge",),
    "funtoo": ("emerge",),
    "calculate": ("emerge",),
    "solus": ("eopkg",),
    "nixos": ("nix-env",),
    "guix": ("guix",),
    "mageia": ("dnf", "urpmi"),
    "openmandriva": ("dnf", "urpmi"),
    "clear-linux-os": ("swupd",),
    "clearlinux": ("swupd",),
}

FALLBACK_MANAGERS = (
    "pacman", "apt-get", "dnf", "yum", "tdnf", "zypper",
    "apk", "xbps-install", "emerge", "eopkg", "nix-env",
    "guix", "urpmi", "swupd", "brew",
)

PACKAGE_SPECS = {
    "btop": {
        "bin": "btop",
        "pacman": "btop", "apt-get": "btop", "dnf": "btop", "yum": "btop", "tdnf": "btop",
        "zypper": "btop", "apk": "btop", "xbps-install": "btop",
        "emerge": "sys-process/btop", "eopkg": "btop", "nix-env": "nixpkgs.btop",
        "guix": "btop", "urpmi": "btop", "swupd": "sysadmin-basic",
        "brew": "btop", "pkg": "btop",
    },
    "fastfetch": {
        "bin": "fastfetch",
        "pacman": "fastfetch", "apt-get": "fastfetch", "dnf": "fastfetch", "yum": "fastfetch", "tdnf": "fastfetch",
        "zypper": "fastfetch", "apk": "fastfetch", "xbps-install": "fastfetch",
        "emerge": "app-misc/fastfetch", "eopkg": "fastfetch", "nix-env": "nixpkgs.fastfetch",
        "guix": "fastfetch", "urpmi": "fastfetch",
        "brew": "fastfetch", "pkg": "fastfetch", "winget": "Fastfetch-cli.Fastfetch",
    },
    "fish": {
        "bin": "fish",
        "pacman": "fish", "apt-get": "fish", "dnf": "fish", "yum": "fish", "tdnf": "fish",
        "zypper": "fish", "apk": "fish", "xbps-install": "fish-shell",
        "emerge": "app-shells/fish", "eopkg": "fish", "nix-env": "nixpkgs.fish",
        "guix": "fish", "urpmi": "fish", "swupd": "shells",
        "brew": "fish", "pkg": "fish",
    },
    "starship": {
        "bin": "starship",
        "pacman": "starship", "apt-get": "starship", "dnf": "starship", "yum": "starship",
        "zypper": "starship", "apk": "starship", "xbps-install": "starship",
        "emerge": "app-shells/starship", "eopkg": "starship", "nix-env": "nixpkgs.starship",
        "guix": "starship", "urpmi": "starship",
        "brew": "starship", "pkg": "starship", "winget": "Starship.Starship",
    },
    "kitty": {
        "bin": "kitty",
        "pacman": "kitty", "apt-get": "kitty", "dnf": "kitty", "yum": "kitty",
        "zypper": "kitty", "apk": "kitty", "xbps-install": "kitty",
        "emerge": "x11-terms/kitty", "eopkg": "kitty", "nix-env": "nixpkgs.kitty",
        "guix": "kitty", "urpmi": "kitty",
        "brew_cask": "kitty",
    },
    "alacritty": {
        "bin": "alacritty",
        "pacman": "alacritty", "apt-get": "alacritty", "dnf": "alacritty", "yum": "alacritty",
        "zypper": "alacritty", "apk": "alacritty", "xbps-install": "alacritty",
        "emerge": "x11-terms/alacritty", "eopkg": "alacritty", "nix-env": "nixpkgs.alacritty",
        "guix": "alacritty", "urpmi": "alacritty",
        "brew_cask": "alacritty", "winget": "Alacritty.Alacritty",
    },
    "ghostty": {
        "bin": "ghostty",
        "pacman": "ghostty", "dnf": "ghostty", "yum": "ghostty",
        "zypper": "ghostty", "apk": "ghostty", "xbps-install": "ghostty",
        "emerge": "x11-terms/ghostty", "eopkg": "ghostty", "nix-env": "nixpkgs.ghostty",
        "brew_cask": "ghostty",
    },
    "wezterm": {
        "bin": "wezterm",
        "pacman": "wezterm", "dnf": "wezterm", "yum": "wezterm",
        "zypper": "wezterm", "xbps-install": "wezterm",
        "emerge": "x11-terms/wezterm", "eopkg": "wezterm", "nix-env": "nixpkgs.wezterm",
        "brew_cask": "wezterm", "winget": "wez.wezterm",
    },
    "foot": {
        "bin": "foot",
        "pacman": "foot", "apt-get": "foot", "dnf": "foot", "yum": "foot",
        "zypper": "foot", "apk": "foot", "xbps-install": "foot",
        "emerge": "gui-apps/foot", "eopkg": "foot", "nix-env": "nixpkgs.foot",
        "guix": "foot", "urpmi": "foot",
    },
}


def _is_root():
    return hasattr(os, "geteuid") and os.geteuid() == 0


def _elevate(cmd):
    """Prepend sudo or doas unless already running as root."""
    if _is_root():
        return list(cmd)
    if shutil.which("sudo"):
        return ["sudo", *cmd]
    if shutil.which("doas"):
        return ["doas", *cmd]
    return ["sudo", *cmd]


def _unique_pkgs(missing_keys, mgr):
    seen = []
    for k in missing_keys:
        pkg = PACKAGE_SPECS[k].get(mgr)
        if pkg and pkg not in seen:
            seen.append(pkg)
    return seen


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
        for mgr in BASE_DISTRO_MANAGERS.get(family, ()):
            if shutil.which(mgr):
                return mgr

    for mgr in FALLBACK_MANAGERS:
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
        pkgs = _unique_pkgs(missing_keys, "pacman")
        if pkgs:
            cmds.append(_elevate(["pacman", "-S", "--needed", *pkgs]))
    elif mgr == "apt-get":
        pkgs = _unique_pkgs(missing_keys, "apt-get")
        if pkgs:
            cmds.append(_elevate(["apt-get", "update"]))
            cmds.append(_elevate(["apt-get", "install", "-y", *pkgs]))
    elif mgr in ("dnf", "yum", "tdnf"):
        pkgs = _unique_pkgs(missing_keys, mgr)
        if pkgs:
            cmds.append(_elevate([mgr, "install", "-y", *pkgs]))
    elif mgr == "zypper":
        pkgs = _unique_pkgs(missing_keys, "zypper")
        if pkgs:
            cmds.append(_elevate(["zypper", "install", "-y", *pkgs]))
    elif mgr == "apk":
        pkgs = _unique_pkgs(missing_keys, "apk")
        if pkgs:
            cmds.append(_elevate(["apk", "add", *pkgs]))
    elif mgr == "xbps-install":
        pkgs = _unique_pkgs(missing_keys, "xbps-install")
        if pkgs:
            cmds.append(_elevate(["xbps-install", "-Sy", *pkgs]))
    elif mgr == "emerge":
        pkgs = _unique_pkgs(missing_keys, "emerge")
        if pkgs:
            cmds.append(_elevate(["emerge", "--ask=n", "--noreplace", *pkgs]))
    elif mgr == "eopkg":
        pkgs = _unique_pkgs(missing_keys, "eopkg")
        if pkgs:
            cmds.append(_elevate(["eopkg", "install", "-y", *pkgs]))
    elif mgr == "urpmi":
        pkgs = _unique_pkgs(missing_keys, "urpmi")
        if pkgs:
            cmds.append(_elevate(["urpmi", "--auto", *pkgs]))
    elif mgr == "swupd":
        pkgs = _unique_pkgs(missing_keys, "swupd")
        if pkgs:
            cmds.append(_elevate(["swupd", "bundle-add", *pkgs]))
    elif mgr == "nix-env":
        pkgs = _unique_pkgs(missing_keys, "nix-env")
        if pkgs:
            cmds.append(["nix-env", "-iA", *pkgs])
    elif mgr == "guix":
        pkgs = _unique_pkgs(missing_keys, "guix")
        if pkgs:
            cmds.append(["guix", "install", *pkgs])
    elif mgr == "pkg":
        pkgs = _unique_pkgs(missing_keys, "pkg")
        if pkgs:
            cmds.append(["pkg", "install", "-y", *pkgs])
    elif mgr == "brew":
        formulae = _unique_pkgs(missing_keys, "brew")
        casks = _unique_pkgs(missing_keys, "brew_cask")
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


def needs_sudo_prompt(cmds):
    """Return True if any command uses sudo and credentials are not currently cached."""
    if _is_root() or not any(cmd and cmd[0] == "sudo" for cmd in cmds):
        return False
    try:
        res = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=3)
        return res.returncode != 0
    except (OSError, subprocess.SubprocessError):
        return True


def stream_install_commands(cmds, on_line):
    """Run package commands and stream stdout/stderr lines via on_line(text)."""
    for cmd in cmds:
        run_cmd = list(cmd)
        if "pacman" in run_cmd[:2] and "--noconfirm" not in run_cmd:
            run_cmd.insert(run_cmd.index("pacman") + 2, "--noconfirm")
        on_line(f"$ {' '.join(run_cmd)}")
        try:
            proc = subprocess.Popen(
                run_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            assert proc.stdout is not None
            for raw in proc.stdout:
                line = raw.rstrip("\r\n")
                if "\r" in line:
                    line = line.rsplit("\r", 1)[-1]
                if line:
                    on_line("  " + line)
            rc = proc.wait()
            if rc != 0:
                on_line(f"! command exited with code {rc}")
                return False
        except OSError as exc:
            on_line(f"! failed to run {run_cmd[0]}: {exc}")
            return False
    on_line("✓ package installation finished.")
    return True


def run_install_commands(cmds):
    for cmd in cmds:
        print(f"\n$ {' '.join(cmd)}")
        res = subprocess.run(cmd)
        if res.returncode != 0:
            print(f"raindrops: command exited with code {res.returncode}")
            return False
    return True
