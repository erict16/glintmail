#!/bin/sh
# Installs the glintmail command on macOS or Linux, without the app:
#   curl -fsSL https://erict16.github.io/glintmail/install.sh | sh
# It puts glintmail (from PyPI) in its own Python environment and a `glintmail` link in ~/.local/bin.
# Run the same line again to update. To remove it: rm -rf ~/.local/share/glintmail/cli ~/.local/bin/glintmail
set -eu

DIR="${GLINTMAIL_CLI_DIR:-$HOME/.local/share/glintmail/cli}"
BIN="${GLINTMAIL_BIN_DIR:-$HOME/.local/bin}"

PY=""
for p in python3 python3.13 python3.12 python3.11 python3.10 python; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    PY="$p"; break
  fi
done
if [ -z "$PY" ]; then
  echo "glintmail needs Python 3.10 or newer. Install it first, then run this line again." >&2
  echo "  macOS: https://www.python.org/downloads/   Debian/Ubuntu: sudo apt install python3 python3-venv" >&2
  exit 1
fi

echo "Installing glintmail with $("$PY" --version 2>&1)..."
if ! "$PY" -m venv "$DIR" >/dev/null 2>&1; then
  echo "Python could not make its own environment (the venv module is missing)." >&2
  echo "  Debian/Ubuntu: sudo apt install python3-venv   then run this line again." >&2
  exit 1
fi
"$DIR/bin/python" -m pip install --quiet --disable-pip-version-check --upgrade "${GLINTMAIL_PIP_SPEC:-glintmail}"
echo "curl -fsSL https://erict16.github.io/glintmail/install.sh | sh" > "$DIR/glintmail-install"

mkdir -p "$BIN"
ln -sf "$DIR/bin/glintmail" "$BIN/glintmail"
"$BIN/glintmail" --version

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo
     echo "Add $BIN to your PATH, then open a new terminal:"
     echo "  echo 'export PATH=\"$BIN:\$PATH\"' >> ~/.profile" ;;
esac
echo
echo "Next: glintmail setup   (sign in to your mailbox)"
