#!/usr/bin/env bash
# Papyrus reader for Linux: bash papyrus_reader.sh sites.tsv
# On a Mac it installs, but our test there did not finish a picture.
# It installs everything in ~/.papyrus-reader. To uninstall, delete that folder.
set -euo pipefail
[ -f "${1:-}" ] || { echo "Usage: bash papyrus_reader.sh sites.tsv"; exit 1; }
sites="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
out="$(dirname "$sites")/papyrus_results"
app="$HOME/.papyrus-reader"
export UV_PYTHON_INSTALL_DIR="$app/python" UV_CACHE_DIR="$app/cache"
mkdir -p "$app" && cd "$app"

if [ ! -f installed.txt ]; then
  echo "Installing. Only the first time; it downloads from 1 to 4 GB..."
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) system=x86_64-unknown-linux-gnu ;;
    Linux-aarch64) system=aarch64-unknown-linux-gnu ;;
    Darwin-arm64) system=aarch64-apple-darwin ;;
    *) echo "This system is not supported: $(uname -sm)"; exit 1 ;;
  esac
  curl -fL --retry 3 "https://github.com/astral-sh/uv/releases/download/0.11.32/uv-$system.tar.gz" | tar -xz --strip-components=1
  ./uv venv --clear --seed --python 3.12 env
  ./uv pip install --python env --torch-backend=auto torch torchvision numpy pillow
  touch installed.txt
fi

curl -fsSL --retry 3 -o read_sites.new https://raw.githubusercontent.com/miguelvb/vesuvius-sheet-neighbours/main/explorer_reader/read_sites.py && mv read_sites.new read_sites.py
# shellcheck disable=SC2086
env/bin/python -u read_sites.py "$sites" --out "$out" --save-sheets "$out/sheets" --work reader_files ${READ_OPTIONS:-}
echo "Your pictures are in $out"
