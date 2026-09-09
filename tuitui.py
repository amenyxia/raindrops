"""Shared no-dependency TUI helpers for raindrops tool installers.

Lives at the repo root so each .config/<tool>/install.py can `import tuitui`
(the repo root is on sys.path when the runtime runs from the clone/checkout).
"""


def ask(prompt, default):
    """Read one line; fall back to the default on EOF (non-interactive)."""
    try:
        v = input(prompt).strip()
    except EOFError:
        return str(default)
    return v if v else str(default)


def pick(prompt, options, default=1):
    """Numbered single-choice picker. Returns (label, index)."""
    for i, o in enumerate(options, 1):
        print(f"  {i}) {o}")
    n = ask(f"{prompt} [1-{len(options)}] (default {default}): ", default)
    i = int(n) if n.isdigit() and 1 <= int(n) <= len(options) else default
    return options[i - 1], i
