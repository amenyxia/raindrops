#!/bin/sh
# raindrops bootstrap for Linux, macOS, and Termux
#
# Remote:
#   curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh
# Remote with args:
#   curl -fsSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh -s -- all
# Local:
#   ./install.sh

set -u

REPO_URL="${REPO_URL:-https://github.com/amenyxia/raindrops}"
RAINDROPS_TARBALL_URL="${RAINDROPS_TARBALL_URL:-${REPO_URL%.git}/archive/refs/heads/master.tar.gz}"
RAINDROPS_REMOTE="${RAINDROPS_REMOTE:-0}"
CACHE_ROOT="${XDG_CACHE_HOME:-$HOME/.cache}/raindrops"

find_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      if "$c" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
        command -v "$c"
        return 0
      fi
    fi
  done
  for p in "${PREFIX:-}/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    if [ -n "$p" ] && [ -x "$p" ]; then
      if "$p" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)" >/dev/null 2>&1; then
        echo "$p"
        return 0
      fi
    fi
  done
  return 1
}

python_install_cmd() {
  ELEV=""
  if [ "$(id -u 2>/dev/null || echo 1)" -ne 0 ]; then
    if command -v sudo >/dev/null 2>&1; then
      ELEV="sudo "
    elif command -v doas >/dev/null 2>&1; then
      ELEV="doas "
    fi
  fi
  if [ -n "${TERMUX_VERSION:-}" ] && command -v pkg >/dev/null 2>&1; then
    echo "pkg install -y python"
  elif command -v pacman >/dev/null 2>&1; then
    echo "${ELEV}pacman -S --needed --noconfirm python"
  elif command -v apt-get >/dev/null 2>&1; then
    echo "${ELEV}apt-get update && ${ELEV}apt-get install -y python3"
  elif command -v dnf >/dev/null 2>&1; then
    echo "${ELEV}dnf install -y python3"
  elif command -v yum >/dev/null 2>&1; then
    echo "${ELEV}yum install -y python3"
  elif command -v tdnf >/dev/null 2>&1; then
    echo "${ELEV}tdnf install -y python3"
  elif command -v zypper >/dev/null 2>&1; then
    echo "${ELEV}zypper install -y python3"
  elif command -v apk >/dev/null 2>&1; then
    echo "${ELEV}apk add python3"
  elif command -v xbps-install >/dev/null 2>&1; then
    echo "${ELEV}xbps-install -Sy python3"
  elif command -v eopkg >/dev/null 2>&1; then
    echo "${ELEV}eopkg install -y python3"
  elif command -v brew >/dev/null 2>&1; then
    echo "brew install python"
  else
    return 1
  fi
}

PY="$(find_python)" || {
  INSTALL_CMD="$(python_install_cmd 2>/dev/null || true)"
  if [ -n "$INSTALL_CMD" ] && [ -t 1 ] && [ -r /dev/tty ]; then
    printf "raindrops: Python 3.8+ not found. Install it now with '%s'? [Y/n] " "$INSTALL_CMD" >/dev/tty
    IFS= read -r ANS </dev/tty || ANS="n"
    case "$ANS" in
      ""|y|Y|yes|YES)
        sh -c "$INSTALL_CMD" </dev/tty || {
          echo "raindrops: failed to install python3." >&2
          exit 1
        }
        PY="$(find_python)" || {
          echo "raindrops: python3 still not found after install." >&2
          exit 1
        }
        ;;
      *)
        echo "raindrops: Python 3.8+ is required. Run: $INSTALL_CMD" >&2
        exit 1
        ;;
    esac
  elif [ -n "$INSTALL_CMD" ]; then
    echo "raindrops: Python 3.8+ not found. Install it with: $INSTALL_CMD" >&2
    exit 1
  else
    echo "raindrops: no Python 3.8+ interpreter found. Install python3 and re-run." >&2
    exit 1
  fi
}

if ! "$PY" - <<'PYCHECK'
import importlib, sys
if sys.version_info < (3, 8):
    print(f"raindrops: needs Python 3.8+ (found {sys.version.split()[0]}).", file=sys.stderr)
    raise SystemExit(1)
for m in ("argparse", "importlib", "json", "os", "re", "shutil", "tempfile"):
    try:
        importlib.import_module(m)
    except ImportError:
        print(f"raindrops: missing stdlib module: {m}", file=sys.stderr)
        raise SystemExit(1)
PYCHECK
then
  exit 1
fi

TMPDIR_ROOT=""
cleanup() {
  if [ -n "$TMPDIR_ROOT" ] && [ -d "$TMPDIR_ROOT" ]; then
    rm -rf "$TMPDIR_ROOT"
  fi
}
trap cleanup EXIT INT TERM

# Parse args to decide whether TUI or persistent cache is requested
WANT_TUI=1
USE_CACHE=0
SKIP_NEXT=0
for arg in "$@"; do
  if [ "$SKIP_NEXT" -eq 1 ]; then
    SKIP_NEXT=0
    continue
  fi
  case "$arg" in
    --no-tui|-h|--help|-l|--list|--cleanup|--cleanup-backups)
      WANT_TUI=0
      ;;
    --cache)
      USE_CACHE=1
      ;;
    -t|--theme|-f|--font)
      SKIP_NEXT=1
      ;;
    --theme=*|--font=*|-n|--dry-run|--install-packages|-*)
      ;;
    *)
      WANT_TUI=0
      ;;
  esac
done

SCRIPT_DIR=""
if [ "$RAINDROPS_REMOTE" != "1" ] && [ -f "$0" ]; then
  SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/install.py" ] && [ -d "$SCRIPT_DIR/.config" ]; then
  REPO_DIR="$SCRIPT_DIR"
else
  TMPDIR_ROOT="$(mktemp -d 2>/dev/null || mktemp -d -t raindrops)"
  REPO_DIR="$TMPDIR_ROOT/repo"
  echo "raindrops: fetching repo..."
  FETCHED=0
  if command -v git >/dev/null 2>&1; then
    # Sparse clone skips assets/preview.gif (~1.8 MB) so remote startup stays fast
    if git clone --depth 1 --filter=blob:none --sparse "$REPO_URL" "$REPO_DIR" >/dev/null 2>&1 \
       && git -C "$REPO_DIR" sparse-checkout set --no-cone '/*' '!/assets' >/dev/null 2>&1; then
      FETCHED=1
    else
      rm -rf "$REPO_DIR"
      if git clone --depth 1 "$REPO_URL" "$REPO_DIR" >/dev/null 2>&1; then
        FETCHED=1
      fi
    fi
  fi
  if [ "$FETCHED" -eq 0 ]; then
    # Fallback when git is missing or clone fails: download tarball using Python stdlib
    if ! "$PY" - "$RAINDROPS_TARBALL_URL" "$REPO_DIR" <<'PYFETCH'
import io, os, sys, tarfile, urllib.request
url, dest = sys.argv[1], sys.argv[2]
req = urllib.request.Request(url, headers={"User-Agent": "raindrops/1.0"})
with urllib.request.urlopen(req, timeout=30) as resp:
    data = resp.read()
os.makedirs(dest, exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
    for m in tf.getmembers():
        parts = m.name.split("/", 1)
        if len(parts) < 2 or not parts[1]:
            continue
        rel = parts[1]
        if rel == "assets" or rel.startswith("assets/"):
            continue
        target = os.path.normpath(os.path.join(dest, rel))
        if not target.startswith(os.path.normpath(dest) + os.sep):
            continue
        if m.isdir():
            os.makedirs(target, exist_ok=True)
        elif m.isfile():
            os.makedirs(os.path.dirname(target), exist_ok=True)
            src = tf.extractfile(m)
            if src is not None:
                with open(target, "wb") as out:
                    out.write(src.read())
                if m.mode & 0o111:
                    os.chmod(target, 0o755)
PYFETCH
    then
      echo "raindrops: could not fetch $REPO_URL (neither git clone nor archive download succeeded)." >&2
      exit 1
    fi
  fi
fi

# Re-attach /dev/tty when piped through curl | sh so interactive input works
USE_DEV_TTY=0
if [ -t 0 ] && [ -t 1 ]; then
  :
elif [ -t 1 ] && [ -r /dev/tty ] && sh -c 'true </dev/tty' 2>/dev/null; then
  USE_DEV_TTY=1
else
  WANT_TUI=0
fi

RUN_PY="$PY"
EXTRA_PYTHONPATH=""

if [ "$WANT_TUI" -eq 1 ]; then
  if "$PY" -c "import textual" >/dev/null 2>&1; then
    :
  elif [ "$USE_CACHE" -eq 1 ] && [ -d "$CACHE_ROOT/deps" ] && PYTHONPATH="$CACHE_ROOT/deps${PYTHONPATH:+:$PYTHONPATH}" "$PY" -c "import textual" >/dev/null 2>&1; then
    EXTRA_PYTHONPATH="$CACHE_ROOT/deps"
  elif [ "$USE_CACHE" -eq 1 ] && [ -x "$CACHE_ROOT/venv/bin/python" ] && "$CACHE_ROOT/venv/bin/python" -c "import textual" >/dev/null 2>&1; then
    RUN_PY="$CACHE_ROOT/venv/bin/python"
  else
    if [ "$USE_CACHE" -eq 1 ]; then
      mkdir -p "$CACHE_ROOT"
      DEPS_DIR="$CACHE_ROOT/deps"
      VENV_DIR="$CACHE_ROOT/venv"
      echo "raindrops: setting up TUI deps (cached at $CACHE_ROOT; run --cleanup to remove)..."
    else
      if [ -z "$TMPDIR_ROOT" ]; then
        TMPDIR_ROOT="$(mktemp -d)"
      fi
      DEPS_DIR="$TMPDIR_ROOT/deps"
      VENV_DIR="$TMPDIR_ROOT/venv"
      echo "raindrops: setting up temporary TUI deps..."
    fi

    # Prefer --target + --no-compile (skips slow venv/ensurepip creation and .pyc compilation)
    if command -v uv >/dev/null 2>&1 && uv pip install --quiet --target "$DEPS_DIR" --python "$PY" --only-binary=:all: textual >/dev/null 2>&1; then
      EXTRA_PYTHONPATH="$DEPS_DIR"
    elif "$PY" -m pip install --quiet --disable-pip-version-check --no-compile --only-binary=:all: --break-system-packages --target "$DEPS_DIR" textual >/dev/null 2>&1; then
      EXTRA_PYTHONPATH="$DEPS_DIR"
    elif "$PY" -m pip install --quiet --disable-pip-version-check --no-compile --only-binary=:all: --target "$DEPS_DIR" textual >/dev/null 2>&1; then
      EXTRA_PYTHONPATH="$DEPS_DIR"
    elif "$PY" -m venv "$VENV_DIR" >/dev/null 2>&1 && "$VENV_DIR/bin/pip" install --quiet --disable-pip-version-check --no-compile textual >/dev/null 2>&1; then
      RUN_PY="$VENV_DIR/bin/python"
    else
      echo "raindrops: Textual unavailable, falling back to plain-text prompts." >&2
    fi
  fi
fi

if [ -n "$EXTRA_PYTHONPATH" ]; then
  export PYTHONPATH="${EXTRA_PYTHONPATH}${PYTHONPATH:+:$PYTHONPATH}"
fi

if [ "$USE_DEV_TTY" -eq 1 ]; then
  "$RUN_PY" "$REPO_DIR/install.py" "$@" </dev/tty
else
  "$RUN_PY" "$REPO_DIR/install.py" "$@"
fi
exit $?
