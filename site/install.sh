#!/bin/sh
# Installs the raymail command on macOS or Linux, without the app:
#   curl -fsSL https://erict16.github.io/raymail/install.sh | sh
# It puts raymail (from PyPI) in its own Python environment and a `raymail` link in ~/.local/bin.
# Run the same line again to update. To remove it: rm -rf ~/.local/share/raymail/cli ~/.local/bin/raymail
set -eu

DIR="${RAYMAIL_CLI_DIR:-$HOME/.local/share/raymail/cli}"
BIN="${RAYMAIL_BIN_DIR:-$HOME/.local/bin}"

PY=""
for p in python3 python3.13 python3.12 python3.11 python3.10 python; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    PY="$p"; break
  fi
done
if [ -z "$PY" ]; then
  echo "raymail needs Python 3.10 or newer. Install it first, then run this line again." >&2
  echo "  macOS: https://www.python.org/downloads/   Debian/Ubuntu: sudo apt install python3 python3-venv" >&2
  exit 1
fi

echo "Installing raymail with $("$PY" --version 2>&1)..."
if ! "$PY" -m venv "$DIR" >/dev/null 2>&1; then
  echo "Python could not make its own environment (the venv module is missing)." >&2
  echo "  Debian/Ubuntu: sudo apt install python3-venv   then run this line again." >&2
  exit 1
fi
"$DIR/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade raymail
echo "curl -fsSL https://erict16.github.io/raymail/install.sh | sh" > "$DIR/raymail-install"

mkdir -p "$BIN"
ln -sf "$DIR/bin/raymail" "$BIN/raymail"
"$BIN/raymail" --version

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo
     echo "Add $BIN to your PATH, then open a new terminal:"
     echo "  echo 'export PATH=\"$BIN:\$PATH\"' >> ~/.profile" ;;
esac
echo
echo "Next: raymail setup   (sign in to your mailbox)"
