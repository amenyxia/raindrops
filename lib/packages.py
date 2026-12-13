"""Missing-binary checks, package manager commands, and release fallbacks."""
import json
import os
import platform
import shlex
import shutil
import stat
import subprocess
import tarfile
import tempfile
import urllib.request

# Base distro and popular derivative IDs -> preferred package managers in order.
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
    "archcraft": ("pacman",),
    "blackarch": ("pacman",),
    "rebornos": ("pacman",),
    "mabox": ("pacman",),
    "biglinux": ("pacman",),
    "omarchy": ("pacman",),
    "parabola": ("pacman",),
    "hyperbola": ("pacman",),
    "archbang": ("pacman",),
    "crystal": ("pacman",),
    "holoiso": ("pacman",),
    "chimeraos": ("pacman",),
    "kaos": ("pacman",),
    # Debian / Ubuntu family
    "debian": ("apt-get",),
    "ubuntu": ("apt-get",),
    "linuxmint": ("apt-get",),
    "lmde": ("apt-get",),
    "pop": ("apt-get",),
    "elementary": ("apt-get",),
    "elementaryos": ("apt-get",),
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
    "ubuntubudgie": ("apt-get",),
    "ubuntumate": ("apt-get",),
    "ubuntustudio": ("apt-get",),
    "neon": ("apt-get",),
    "antix": ("apt-get",),
    "tails": ("apt-get",),
    "sparky": ("apt-get",),
    "q4os": ("apt-get",),
    "bodhi": ("apt-get",),
    "lite": ("apt-get",),
    "linuxlite": ("apt-get",),
    "tuxedo": ("apt-get",),
    "rhino": ("apt-get",),
    "vanilla": ("apt-get",),
    "anduin": ("apt-get",),
    "pika": ("apt-get",),
    "drauger": ("apt-get",),
    "regolith": ("apt-get",),
    "siduction": ("apt-get",),
    "trisquel": ("apt-get",),
    "pureos": ("apt-get",),
    "knoppix": ("apt-get",),
    "whonix": ("apt-get",),
    "proxmox": ("apt-get",),
    "pardus": ("apt-get",),
    "endless": ("apt-get",),
    "bunsenlabs": ("apt-get",),
    "voyager": ("apt-get",),
    "netrunner": ("apt-get",),
    "altlinux": ("apt-get",),
    "alt": ("apt-get",),
    "pclinuxos": ("apt-get",),
    # Red Hat / Fedora / Atomic family
    "fedora": ("dnf", "rpm-ostree", "yum"),
    "nobara": ("dnf", "yum"),
    "ultramarine": ("dnf", "yum"),
    "bazzite": ("rpm-ostree", "dnf"),
    "bluefin": ("rpm-ostree", "dnf"),
    "aurora": ("rpm-ostree", "dnf"),
    "silverblue": ("rpm-ostree", "dnf"),
    "kinoite": ("rpm-ostree", "dnf"),
    "rhel": ("dnf", "yum"),
    "almalinux": ("dnf", "yum"),
    "rocky": ("dnf", "yum"),
    "centos": ("dnf", "yum"),
    "ol": ("dnf", "yum"),
    "amzn": ("dnf", "yum"),
    "cloudlinux": ("dnf", "yum"),
    "eurolinux": ("dnf", "yum"),
    "scientific": ("dnf", "yum"),
    "qubes": ("dnf", "yum"),
    "miraclelinux": ("dnf", "yum"),
    "azurelinux": ("tdnf", "dnf", "yum"),
    "mariner": ("tdnf", "dnf", "yum"),
    "photon": ("tdnf",),
    # SUSE family
    "suse": ("zypper",),
    "opensuse": ("zypper",),
    "opensuse-tumbleweed": ("zypper",),
    "opensuse-leap": ("zypper",),
    "opensuse-microos": ("zypper",),
    "opensuse-slowroll": ("zypper",),
    "sles": ("zypper",),
    "sled": ("zypper",),
    "regataos": ("zypper",),
    "gecko": ("zypper",),
    # Alpine / apk family
    "alpine": ("apk",),
    "postmarketos": ("apk",),
    "chimera": ("apk",),
    "adelie": ("apk",),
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
    "mandriva": ("dnf", "urpmi"),
    "rosa": ("dnf", "urpmi"),
    "clear-linux-os": ("swupd",),
    "clearlinux": ("swupd",),
    "slackware": ("slackpkg",),
    "salix": ("slackpkg",),
    "openwrt": ("apk", "opkg"),
    # BSDs
    "freebsd": ("freebsd-pkg",),
    "ghostbsd": ("freebsd-pkg",),
    "openbsd": ("pkg_add",),
}

FALLBACK_MANAGERS = (
    "pacman", "apt-get", "dnf", "rpm-ostree", "yum", "tdnf", "zypper",
    "apk", "xbps-install", "emerge", "eopkg", "nix-env",
    "guix", "urpmi", "swupd", "slackpkg", "opkg", "pkg_add", "brew",
)

PACKAGE_SPECS = {
    "btop": {
        "bin": "btop",
        "pacman": "btop", "apt-get": "btop", "dnf": "btop", "rpm-ostree": "btop", "yum": "btop", "tdnf": "btop",
        "zypper": "btop", "apk": "btop", "xbps-install": "btop",
        "emerge": "sys-process/btop", "eopkg": "btop", "nix-env": "nixpkgs.btop",
        "guix": "btop", "urpmi": "btop", "swupd": "sysadmin-basic",
        "freebsd-pkg": "btop", "pkg_add": "btop",
        "brew": "btop", "pkg": "btop",
    },
    "fastfetch": {
        "bin": "fastfetch",
        "pacman": "fastfetch", "apt-get": "fastfetch", "dnf": "fastfetch", "rpm-ostree": "fastfetch",
        "yum": "fastfetch", "tdnf": "fastfetch",
        "zypper": "fastfetch", "apk": "fastfetch", "xbps-install": "fastfetch",
        "emerge": "app-misc/fastfetch", "eopkg": "fastfetch", "nix-env": "nixpkgs.fastfetch",
        "guix": "fastfetch", "urpmi": "fastfetch",
        "freebsd-pkg": "fastfetch", "pkg_add": "fastfetch",
        "brew": "fastfetch", "pkg": "fastfetch", "winget": "Fastfetch-cli.Fastfetch",
    },
    "fish": {
        "bin": "fish",
        "pacman": "fish", "apt-get": "fish", "dnf": "fish", "rpm-ostree": "fish",
        "yum": "fish", "tdnf": "fish",
        "zypper": "fish", "apk": "fish", "xbps-install": "fish-shell",
        "emerge": "app-shells/fish", "eopkg": "fish", "nix-env": "nixpkgs.fish",
        "guix": "fish", "urpmi": "fish", "swupd": "shells", "opkg": "fish",
        "freebsd-pkg": "fish", "pkg_add": "fish",
        "brew": "fish", "pkg": "fish",
    },
    "zsh": {
        "bin": "zsh",
        "pacman": "zsh", "apt-get": "zsh", "dnf": "zsh", "rpm-ostree": "zsh",
        "yum": "zsh", "tdnf": "zsh",
        "zypper": "zsh", "apk": "zsh", "xbps-install": "zsh",
        "emerge": "app-shells/zsh", "eopkg": "zsh", "nix-env": "nixpkgs.zsh",
        "guix": "zsh", "urpmi": "zsh", "swupd": "shells", "opkg": "zsh",
        "freebsd-pkg": "zsh", "pkg_add": "zsh",
        "brew": "zsh", "pkg": "zsh",
    },
    "nushell": {
        "bin": "nu",
        "pacman": "nushell", "zypper": "nushell", "apk": "nushell", "xbps-install": "nushell",
        "emerge": "app-shells/nushell", "eopkg": "nushell", "nix-env": "nixpkgs.nushell",
        "guix": "nushell", "freebsd-pkg": "nushell",
        "brew": "nushell", "pkg": "nushell", "winget": "Nushell.Nushell",
    },
    "starship": {
        "bin": "starship",
        "pacman": "starship", "apt-get": "starship",
        "zypper": "starship", "apk": "starship", "xbps-install": "starship",
        "emerge": "app-shells/starship", "eopkg": "starship", "nix-env": "nixpkgs.starship",
        "guix": "starship", "urpmi": "starship",
        "freebsd-pkg": "starship", "pkg_add": "starship",
        "brew": "starship", "pkg": "starship", "winget": "Starship.Starship",
    },
    "kitty": {
        "bin": "kitty",
        "pacman": "kitty", "apt-get": "kitty", "dnf": "kitty", "rpm-ostree": "kitty", "yum": "kitty",
        "zypper": "kitty", "apk": "kitty", "xbps-install": "kitty",
        "emerge": "x11-terms/kitty", "eopkg": "kitty", "nix-env": "nixpkgs.kitty",
        "guix": "kitty", "urpmi": "kitty",
        "freebsd-pkg": "kitty", "pkg_add": "kitty",
        "brew_cask": "kitty",
    },
    "alacritty": {
        "bin": "alacritty",
        "pacman": "alacritty", "apt-get": "alacritty", "dnf": "alacritty", "rpm-ostree": "alacritty", "yum": "alacritty",
        "zypper": "alacritty", "apk": "alacritty", "xbps-install": "alacritty",
        "emerge": "x11-terms/alacritty", "eopkg": "alacritty", "nix-env": "nixpkgs.alacritty",
        "guix": "alacritty", "urpmi": "alacritty",
        "freebsd-pkg": "alacritty", "pkg_add": "alacritty",
        "brew_cask": "alacritty", "winget": "Alacritty.Alacritty",
    },
    "ghostty": {
        "bin": "ghostty",
        "pacman": "ghostty", "dnf": "ghostty", "rpm-ostree": "ghostty", "yum": "ghostty",
        "zypper": "ghostty", "apk": "ghostty", "xbps-install": "ghostty",
        "emerge": "x11-terms/ghostty", "eopkg": "ghostty", "nix-env": "nixpkgs.ghostty",
        "freebsd-pkg": "ghostty",
        "brew_cask": "ghostty",
    },
    "wezterm": {
        "bin": "wezterm",
        "pacman": "wezterm", "dnf": "wezterm", "rpm-ostree": "wezterm", "yum": "wezterm",
        "zypper": "wezterm", "xbps-install": "wezterm",
        "emerge": "x11-terms/wezterm", "eopkg": "wezterm", "nix-env": "nixpkgs.wezterm",
        "freebsd-pkg": "wezterm",
        "brew_cask": "wezterm", "winget": "wez.wezterm",
    },
    "foot": {
        "bin": "foot",
        "pacman": "foot", "apt-get": "foot", "dnf": "foot", "rpm-ostree": "foot", "yum": "foot",
        "zypper": "foot", "apk": "foot", "xbps-install": "foot",
        "emerge": "gui-apps/foot", "eopkg": "foot", "nix-env": "nixpkgs.foot",
        "guix": "foot", "urpmi": "foot",
        "freebsd-pkg": "foot",
    },
    "imagemagick": {
        "bins": ("magick", "convert"),
        "pacman": "imagemagick", "apt-get": "imagemagick",
        "dnf": "ImageMagick", "rpm-ostree": "ImageMagick", "yum": "ImageMagick", "tdnf": "ImageMagick",
        "zypper": "ImageMagick", "apk": "imagemagick", "xbps-install": "ImageMagick",
        "emerge": "media-gfx/imagemagick", "eopkg": "imagemagick", "nix-env": "nixpkgs.imagemagick",
        "guix": "imagemagick", "urpmi": "imagemagick",
        "freebsd-pkg": "ImageMagick7", "pkg_add": "ImageMagick",
        "brew": "imagemagick",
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


def _has_manager_bin(mgr):
    bin_name = "pkg" if mgr == "freebsd-pkg" else mgr
    return bool(shutil.which(bin_name))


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
            if _has_manager_bin(mgr):
                return mgr

    for mgr in FALLBACK_MANAGERS:
        if _has_manager_bin(mgr):
            return mgr
    return None


KITTY_PROTOCOL_TERMINALS = {"kitty", "ghostty", "wezterm"}


def _in_kitty_or_ssh():
    return bool(
        os.environ.get("TERM") == "xterm-kitty"
        or os.environ.get("KITTY_WINDOW_ID")
        or os.environ.get("GHOSTTY_RESOURCES_DIR")
        or os.environ.get("WEZTERM_EXECUTABLE")
        or os.environ.get("SSH_CONNECTION")
        or os.environ.get("SSH_TTY")
    )


def resolve_packages_for_selection(selected_tools, opts_by_tool):
    keys = []
    want_image_logo = False
    has_kitty_term = False
    for mod in selected_tools:
        if mod.NAME == "terminal":
            emu = (opts_by_tool.get("terminal") or {}).get("emulator")
            if emu in KITTY_PROTOCOL_TERMINALS:
                has_kitty_term = True
            if emu in PACKAGE_SPECS and emu not in keys:
                keys.append(emu)
        elif mod.NAME == "shell":
            sh = (opts_by_tool.get("shell") or {}).get("shell")
            if sh in PACKAGE_SPECS and sh not in keys:
                keys.append(sh)
        elif mod.NAME in PACKAGE_SPECS and mod.NAME not in keys:
            keys.append(mod.NAME)
        if mod.NAME == "fastfetch":
            logo = (opts_by_tool.get("fastfetch") or {}).get("logo", "os-png")
            if logo in ("os-png", "custom", "fixed"):
                want_image_logo = True

    if want_image_logo and (has_kitty_term or _in_kitty_or_ssh()):
        if "imagemagick" not in keys:
            keys.append("imagemagick")
    return keys


def _bin_exists(bin_name):
    if shutil.which(bin_name):
        return True
    for d in (os.path.expanduser("~/.local/bin"), "/usr/local/bin"):
        p = os.path.join(d, bin_name)
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return True
    return False


def _spec_installed(spec):
    bins = spec.get("bins") or ((spec["bin"],) if "bin" in spec else ())
    return any(_bin_exists(b) for b in bins)


def find_missing(pkg_keys):
    missing = []
    for key in pkg_keys:
        spec = PACKAGE_SPECS.get(key)
        if spec and not _spec_installed(spec):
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
    elif mgr == "rpm-ostree":
        pkgs = _unique_pkgs(missing_keys, "rpm-ostree")
        if pkgs:
            cmds.append(["rpm-ostree", "install", "--idempotent", *pkgs])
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
    elif mgr == "opkg":
        pkgs = _unique_pkgs(missing_keys, "opkg")
        if pkgs:
            cmds.append(_elevate(["opkg", "update"]))
            cmds.append(_elevate(["opkg", "install", *pkgs]))
    elif mgr == "freebsd-pkg":
        pkgs = _unique_pkgs(missing_keys, "freebsd-pkg")
        if pkgs:
            cmds.append(_elevate(["pkg", "install", "-y", *pkgs]))
    elif mgr == "pkg_add":
        pkgs = _unique_pkgs(missing_keys, "pkg_add")
        if pkgs:
            cmds.append(_elevate(["pkg_add", *pkgs]))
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
    mgr_keys = {"brew", "brew_cask"} if mgr == "brew" else {mgr}
    gh_only = [
        k for k in missing_keys
        if not any(mk in PACKAGE_SPECS[k] for mk in mgr_keys) and has_github_fallback(k, os_name)
    ]
    if gh_only:
        fb_note = f"GitHub release ({', '.join(gh_only)})"
        display = f"{display} + {fb_note}" if display else fb_note
    return mgr, cmds, display


EPEL_DISTROS = {"almalinux", "rocky", "centos", "ol", "cloudlinux", "eurolinux", "scientific"}

# Official GitHub release tarballs used as a fallback on Linux when a distro repo
# does not carry a package (e.g. fastfetch/starship on AlmaLinux/RHEL or older Debian/Ubuntu).
GITHUB_FALLBACKS = {
    "fastfetch": {
        "repo": "fastfetch-cli/fastfetch",
        "bin": "fastfetch",
        "assets": {
            "x86_64": ("fastfetch-linux-amd64-polyfilled.tar.gz", "fastfetch-linux-amd64.tar.gz"),
            "aarch64": ("fastfetch-linux-aarch64-polyfilled.tar.gz", "fastfetch-linux-aarch64.tar.gz"),
            "armv7l": ("fastfetch-linux-armv7l.tar.gz",),
        },
    },
    "starship": {
        "repo": "starship/starship",
        "bin": "starship",
        "assets": {
            "x86_64": ("starship-x86_64-unknown-linux-musl.tar.gz",),
            "aarch64": ("starship-aarch64-unknown-linux-musl.tar.gz",),
            "armv7l": ("starship-arm-unknown-linux-musleabihf.tar.gz",),
        },
    },
    "btop": {
        "repo": "aristocratos/btop",
        "bin": "btop",
        "assets": {
            "x86_64": ("btop-x86_64-unknown-linux-musl.tar.gz",),
            "aarch64": ("btop-aarch64-unknown-linux-musl.tar.gz",),
            "armv7l": ("btop-armv7-unknown-linux-musleabi.tar.gz",),
        },
    },
    "nushell": {
        "repo": "nushell/nushell",
        "bin": "nu",
        "assets": {
            "x86_64": ("-x86_64-unknown-linux-musl.tar.gz",),
            "aarch64": ("-aarch64-unknown-linux-musl.tar.gz",),
            "armv7l": ("-armv7-unknown-linux-musleabihf.tar.gz",),
        },
    },
}


def _norm_arch():
    m = platform.machine().lower()
    if m in ("x86_64", "amd64"):
        return "x86_64"
    if m in ("aarch64", "arm64"):
        return "aarch64"
    if m.startswith("armv7"):
        return "armv7l"
    return m


def has_github_fallback(key, os_name):
    if os_name != "linux" or key not in GITHUB_FALLBACKS:
        return False
    return _norm_arch() in GITHUB_FALLBACKS[key]["assets"]


def _resolve_github_asset(key):
    spec = GITHUB_FALLBACKS.get(key)
    if not spec:
        return None, None
    arch = _norm_arch()
    wanted = spec["assets"].get(arch)
    if not wanted:
        return None, None

    api_url = f"https://api.github.com/repos/{spec['repo']}/releases/latest"
    req = urllib.request.Request(api_url, headers={"User-Agent": "raindrops/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    by_name = {a["name"]: a["browser_download_url"] for a in data.get("assets", [])}
    for pattern in wanted:
        if pattern in by_name:
            return pattern, by_name[pattern]
        for name, dl_url in by_name.items():
            if name.endswith(pattern):
                return name, dl_url
    return None, None


def install_github_fallback(key, on_line):
    """Download and install an official prebuilt Linux binary from GitHub Releases."""
    spec = GITHUB_FALLBACKS.get(key)
    if not spec:
        return False
    bin_name = spec["bin"]
    try:
        asset_name, url = _resolve_github_asset(key)
        if not url:
            on_line(f"  ! no prebuilt {key} release found for {_norm_arch()}")
            return False
        on_line(f"  ↓ downloading {asset_name} from GitHub ({spec['repo']})...")
        dest_dir = "/usr/local/bin" if _is_root() else os.path.expanduser("~/.local/bin")
        os.makedirs(dest_dir, exist_ok=True)
        dest_path = os.path.join(dest_dir, bin_name)

        with tempfile.TemporaryDirectory(prefix="raindrops-bin-") as tmp:
            arc_path = os.path.join(tmp, asset_name)
            req = urllib.request.Request(url, headers={"User-Agent": "raindrops/1.0"})
            with urllib.request.urlopen(req, timeout=60) as resp, open(arc_path, "wb") as out:
                shutil.copyfileobj(resp, out)

            with tarfile.open(arc_path, "r:*") as tf:
                candidates = [
                    m for m in tf.getmembers()
                    if m.isfile() and os.path.basename(m.name) == bin_name
                ]
                if not candidates:
                    on_line(f"  ! could not find {bin_name} binary inside {asset_name}")
                    return False
                # Prefer a path containing /bin/ if multiple files share the basename
                candidates.sort(key=lambda m: (0 if "/bin/" in f"/{m.name}" else 1, len(m.name)))
                member = candidates[0]
                src = tf.extractfile(member)
                if src is None:
                    on_line(f"  ! failed to extract {bin_name} from {asset_name}")
                    return False
                tmp_bin = os.path.join(tmp, bin_name)
                with open(tmp_bin, "wb") as out:
                    shutil.copyfileobj(src, out)
                os.chmod(tmp_bin, os.stat(tmp_bin).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                shutil.move(tmp_bin, dest_path)

        on_line(f"  ✓ installed {bin_name} -> {dest_path}")
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)
        if dest_dir not in path_dirs:
            os.environ["PATH"] = f"{dest_dir}{os.pathsep}{os.environ.get('PATH', '')}"
            on_line(f"  note: add {dest_dir} to your shell PATH to run {bin_name}")
        return True
    except Exception as exc:
        on_line(f"  ! fallback install for {key} failed: {exc}")
        return False


def _maybe_enable_epel(mgr, distro, on_line):
    if mgr not in ("dnf", "yum") or distro not in EPEL_DISTROS:
        return
    try:
        chk = subprocess.run(["rpm", "-q", "epel-release"], capture_output=True, timeout=5)
        if chk.returncode == 0:
            return
    except (OSError, subprocess.SubprocessError):
        return
    on_line("  enabling EPEL repository (epel-release)...")
    _run_streamed_cmd(_elevate([mgr, "install", "-y", "epel-release"]), on_line)


def _run_streamed_cmd(cmd, on_line):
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
        return True
    except OSError as exc:
        on_line(f"! failed to run {run_cmd[0]}: {exc}")
        return False


def _fallback_install_remaining(missing_keys, os_name, distro, distro_like, on_line):
    all_ok = True
    for key in missing_keys:
        spec = PACKAGE_SPECS.get(key)
        if spec and _spec_installed(spec):
            continue
        mgr, single_cmds, _ = build_install_commands([key], os_name, distro=distro, distro_like=distro_like)
        installed = False
        if single_cmds:
            # Skip redundant apt-get/opkg update on per-package retry
            retry_cmds = [c for c in single_cmds if "update" not in c] or single_cmds
            installed = all(_run_streamed_cmd(c, on_line) for c in retry_cmds)
        if not installed and has_github_fallback(key, os_name):
            on_line(f"  {key} not available via {mgr or 'package manager'}; trying official GitHub release...")
            installed = install_github_fallback(key, on_line)
        if not installed:
            on_line(f"  ! could not install {key} automatically; install it manually.")
            all_ok = False
    return all_ok


def needs_sudo_prompt(cmds):
    """Return True if any command uses sudo and credentials are not currently cached."""
    if _is_root() or not any(cmd and cmd[0] == "sudo" for cmd in cmds):
        return False
    try:
        res = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=3)
        return res.returncode != 0
    except (OSError, subprocess.SubprocessError):
        return True


def stream_install_commands(cmds, on_line, missing_keys=None, os_name=None, distro=None, distro_like=None):
    """Run package commands, streaming output via on_line(text), with per-package & release fallbacks."""
    mgr = detect_manager(os_name, distro=distro, distro_like=distro_like) if os_name else None
    if mgr and distro:
        _maybe_enable_epel(mgr, distro, on_line)

    batch_ok = True
    for cmd in cmds:
        if not _run_streamed_cmd(cmd, on_line):
            batch_ok = False
            break

    if missing_keys and os_name:
        still_missing = find_missing(missing_keys)
        if still_missing:
            if not batch_ok:
                on_line("  retrying remaining packages individually with fallbacks...")
            all_ok = _fallback_install_remaining(still_missing, os_name, distro, distro_like, on_line)
            on_line("✓ package installation finished." if all_ok else "! some packages could not be installed.")
            return all_ok

    if batch_ok:
        on_line("✓ package installation finished.")
    return batch_ok


def run_install_commands(cmds, missing_keys=None, os_name=None, distro=None, distro_like=None):
    return stream_install_commands(
        cmds,
        print,
        missing_keys=missing_keys,
        os_name=os_name,
        distro=distro,
        distro_like=distro_like,
    )
