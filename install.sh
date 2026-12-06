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
RAINDROPS_REMOTE="${RAINDROPS_REMOTE:-0}"

find_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      command -v "$c"
      return 0
    fi
  done
  for p in "${PREFIX:-}/bin/python3" /opt/homebrew/bin/python3 /usr/local/bin/python3 /usr/bin/python3; do
    if [ -n "$p" ] && [ -x "$p" ]; then
      echo "$p"
      return 0
    fi
  done
  return 1
}

PY="$(find_python)" || {
  echo "raindrops: no Python 3 interpreter found. Install python3 and re-run." >&2
  exit 1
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

SCRIPT_DIR=""
if [ "$RAINDROPS_REMOTE" != "1" ] && [ -f "$0" ]; then
  SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
fi

if [ -n "$SCRIPT_DIR" ] && [ -f "$SCRIPT_DIR/install.py" ] && [ -d "$SCRIPT_DIR/.config" ]; then
  REPO_DIR="$SCRIPT_DIR"
else
  if ! command -v git >/dev/null 2>&1; then
    echo "raindrops: git not found (needed to clone $REPO_URL)." >&2
    exit 1
  fi
  TMPDIR_ROOT="$(mktemp -d)"
  REPO_DIR="$TMPDIR_ROOT/repo"
  echo "raindrops: cloning $REPO_URL..."
  if ! git clone --depth 1 "$REPO_URL" "$REPO_DIR" >/dev/null 2>&1; then
    echo "raindrops: could not clone $REPO_URL" >&2
    exit 1
  fi
fi

# Skip Textual setup for non-interactive CLI flags or positional tool targets.
WANT_TUI=1
SKIP_NEXT=0
for arg in "$@"; do
  if [ "$SKIP_NEXT" -eq 1 ]; then
    SKIP_NEXT=0
    continue
  fi
  case "$arg" in
    --no-tui|-h|--help|-l|--list)
      WANT_TUI=0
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

# Re-attach /dev/tty when piped through curl | sh so interactive input works.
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
  if ! "$PY" -c "import textual" >/dev/null 2>&1; then
    if [ -z "$TMPDIR_ROOT" ]; then
      TMPDIR_ROOT="$(mktemp -d)"
    fi
    VENV_DIR="$TMPDIR_ROOT/venv"
    DEPS_DIR="$TMPDIR_ROOT/deps"
    echo "raindrops: setting up temporary TUI environment..."
    if command -v uv >/dev/null 2>&1 && uv venv --quiet "$VENV_DIR" >/dev/null 2>&1 && uv pip install --quiet --python "$VENV_DIR/bin/python" textual >/dev/null 2>&1; then
      RUN_PY="$VENV_DIR/bin/python"
    elif "$PY" -m venv "$VENV_DIR" >/dev/null 2>&1 && "$VENV_DIR/bin/pip" install --quiet --disable-pip-version-check textual >/dev/null 2>&1; then
      RUN_PY="$VENV_DIR/bin/python"
    elif "$PY" -m pip install --quiet --disable-pip-version-check --break-system-packages --target "$DEPS_DIR" textual >/dev/null 2>&1; then
      EXTRA_PYTHONPATH="$DEPS_DIR"
    elif "$PY" -m pip install --quiet --disable-pip-version-check --target "$DEPS_DIR" textual >/dev/null 2>&1; then
      EXTRA_PYTHONPATH="$DEPS_DIR"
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
