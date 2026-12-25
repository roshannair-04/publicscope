#!/usr/bin/env bash
# Copy the reviewed backend source tree, never private runtime data.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
lab="${1:-$HOME/Documents/publicscope-lab}"
target="$repo/apps/lab"
if [[ ! -d "$repo/.git" && ! -f "$repo/.git" ]]; then
  echo "Run this from the existing PublicScope Git repository." >&2; exit 1
fi
if [[ -e "$target" ]]; then
  echo "apps/lab already exists; stopping rather than overwriting it." >&2; exit 1
fi
[[ -f "$lab/pyproject.toml" && -f "$lab/uv.lock" && -d "$lab/app" ]] || { echo "Lab source not found: $lab" >&2; exit 1; }
stage="$(mktemp -d "$repo/apps/.lab-import.XXXXXX")"
trap 'rm -rf "$stage"' EXIT
for file in pyproject.toml uv.lock README.md .gitignore .env.example; do
  cp "$lab/$file" "$stage/$file"
done
python3 - "$lab" "$stage" <<'PYCOPY'
from pathlib import Path
from shutil import copy2
import sys
source, destination = map(Path, sys.argv[1:])
for folder in ("app", "tests", "scripts", "docs"):
    root = source / folder
    if not root.is_dir() or root.is_symlink():
        raise SystemExit(f"Missing or symlinked source directory: {root}")
    for path in root.rglob("*"):
        rel = path.relative_to(source)
        if any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
            continue
        if path.is_symlink() or not path.is_file() or path.suffix != (".md" if folder == "docs" else ".py"):
            continue
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        copy2(path, target)
PYCOPY
mv "$stage" "$target"
echo "Copied backend source to apps/lab. Original workspace and private database unchanged."
echo "Review git status and the staged diff before committing. No Git changes made by this script."
