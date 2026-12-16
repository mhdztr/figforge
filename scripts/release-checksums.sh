#!/usr/bin/env bash
# Generate SHA256SUMS for local figforge release artifacts.
# Usage: ./scripts/release-checksums.sh [artifact ...]
set -euo pipefail

shopt -s nullglob
if (($# > 0)); then
	files=("$@")
else
	files=(figma-desktop-*.AppImage figma-desktop_*.deb figma-desktop-*.rpm)
fi

if ((${#files[@]} == 0)); then
	echo 'No release artifacts found.' >&2
	exit 1
fi

sha256sum "${files[@]}" | LC_ALL=C sort -k2
