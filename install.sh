#!/bin/sh
# raindrops — bootstrap
#
# 1. Locate + verify a Python interpreter (several candidate commands/paths).
# 2. Verify git is available.
# 3. git clone the repo to a temp folder.
# 4. Run install.py from the clone.
#
# Remote (any machine):
#   curl -sSL https://raw.githubusercontent.com/amenyxia/raindrops/master/install.sh | sh
# Local (repo checkout):
#   ./install.sh

set -u

REPO_URL="${REPO_URL:-https://github.com/amenyxia/raindrops}"

# 1. Locate a Python interpreter across several candidate commands/paths.
find_python() {
  for c in python3 python; do
    if command -v "$c" >/dev/null 2>&1; then
      command -v "$c"
      return 0
    fi
  done
  for p in /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3; do
    if [ -x "$p" ]; then
      echo "$p"
      return 0
    fi
  done
  return 1
}

PY="$(find_python)" || {
  echo "raindrops: no usable Python interpreter found."
  echo "  tried commands: python3, python"
  echo "  tried paths:   /usr/bin/python3 /usr/local/bin/python3 /opt/homebrew/bin/python3"
  echo "Install python3 (your distro's package manager), then re-run."
  exit 1
}

# 2. Verify version + required standard-library modules.
if ! "$PY" - <<'PYCHECK'
import importlib, sys
needed = ["json", "os", "re", "shutil", "tempfile", "importlib"]
if sys.version_info < (3, 6):
    print(f"raindrops: needs Python 3.6+ (found {sys.version.split()[0]}).")
    raise SystemExit(1)
missing = []
for m in needed:
    try:
        importlib.import_module(m)
    except ImportError:
        missing.append(m)
if missing:
    print("raindrops: interpreter missing modules: " + ", ".join(missing))
    raise SystemExit(1)
print(f"raindrops: using {sys.executable} (Python {sys.version.split()[0]})")
PYCHECK
then
  exit 1
fi

# 3. Verify git.
if ! command -v git >/dev/null 2>&1; then
  echo "raindrops: git not found — needed to clone the repo."
  echo "Install git (e.g. your distro's package manager), then re-run."
  exit 1
fi

# 4. Clone the repo to a temp folder, run install.py from the clone, then clean up.
TMPREPO="$(mktemp -d)"
trap 'rm -rf "$TMPREPO"' EXIT

if ! git clone --depth 1 "$REPO_URL" "$TMPREPO" 2>/dev/null; then
  echo "raindrops: could not clone $REPO_URL"
  exit 1
fi

# 5. Install Textual into the temp clone (.deps) — no system modification.
DEPS="$TMPREPO/.deps"
if ! "$PY" -m pip install --target "$DEPS" textual 2>/dev/null; then
  echo "raindrops: could not install Textual into the temp clone."
  exit 1
fi

# 6. Run the runtime from the clone (Textual resolves from .deps via
#    PYTHONPATH). All arguments passed to this script are forwarded to
#    install.py, e.g. `sh install.sh all` -> `install.py all`.
PYTHONPATH="$DEPS" "$PY" "$TMPREPO/install.py" "$@"
exit $?
