"""Download, verify and launch figforge's Figma Desktop AppImage.

This module intentionally uses only the Python standard library: installing it
must not pull in extra dependencies just to fetch a release from GitHub.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

__all__ = [
    "FigforgeError",
    "APPIMAGE_RE",
    "data_dir",
    "install",
    "installed",
    "launch",
    "latest_release",
    "list_installed",
    "parse_sha256sums",
    "sha256_file",
    "uninstall",
]

__version__ = "0.1.0"

API_BASE = os.environ.get(
    "FIGFORGE_API_BASE", "https://api.github.com/repos/mhdztr/figforge"
)
USER_AGENT = (
    f"figforge-desktop/{__version__} (https://github.com/mhdztr/figforge)"
)

APPIMAGE_RE = re.compile(r"^figma-desktop-([0-9]+\.[0-9]+\.[0-9]+)-amd64\.AppImage$")
VERSION_RE = re.compile(r"Figma-([0-9]+\.[0-9]+\.[0-9]+)-full\.nupkg")


class FigforgeError(RuntimeError):
    """User-facing failure from the installer/launcher."""


def _require_linux() -> None:
    if sys.platform != "linux":
        raise FigforgeError(
            "figforge-desktop builds are available for Linux x86_64 only."
        )


def data_dir() -> Path:
    """Directory holding managed AppImages and the install state file."""
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "figforge"


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or str(Path.home() / ".cache")
    return Path(base) / "figforge"


def state_path() -> Path:
    return data_dir() / "installed.json"


def _request(url: str, accept: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": accept}
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise FigforgeError(f"GitHub returned HTTP {exc.code} for {url}") from exc
    except urllib.error.URLError as exc:
        raise FigforgeError(f"Could not reach {url}: {exc.reason}") from exc


def latest_release(tag: Optional[str] = None) -> Dict[str, Any]:
    """Return the GitHub release JSON for the latest release or an exact tag."""
    if tag:
        if not re.fullmatch(r"v[0-9A-Za-z.\-]+", tag):
            raise FigforgeError(f"Invalid release tag: {tag!r}")
        url = f"{API_BASE}/releases/tags/{tag}"
    else:
        url = f"{API_BASE}/releases/latest"
    payload = _request(url, "application/vnd.github+json")
    try:
        release = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise FigforgeError("GitHub returned malformed release JSON") from exc
    if not isinstance(release, dict) or "assets" not in release:
        raise FigforgeError("Unexpected release payload from GitHub")
    return release


def _assets(release: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    by_name = {
        asset["name"]: asset
        for asset in release.get("assets", [])
        if isinstance(asset, dict) and asset.get("name")
    }
    appimages = [name for name in by_name if APPIMAGE_RE.match(name)]
    if not appimages:
        raise FigforgeError("Release has no Linux x86_64 AppImage asset")
    checksums = by_name.get("SHA256SUMS")
    if checksums is None:
        raise FigforgeError("Release has no SHA256SUMS asset")
    appimage_name = sorted(appimages)[-1]
    return by_name[appimage_name], checksums


def parse_sha256sums(text: str) -> Dict[str, str]:
    """Parse a coreutils-style SHA256SUMS file into {filename: digest}."""
    result: Dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(maxsplit=1)
        if len(parts) != 2:
            continue
        digest, name = parts
        name = name.lstrip("*")
        if re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            result[Path(name).name] = digest.lower()
    return result


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, "Accept": "application/octet-stream"}
    )
    partial = destination.with_name(destination.name + ".part")
    try:
        with urllib.request.urlopen(request, timeout=300) as response, open(
            partial, "wb"
        ) as output:
            shutil.copyfileobj(response, output, length=1024 * 1024)
        os.replace(partial, destination)
    except urllib.error.HTTPError as exc:
        raise FigforgeError(f"Download failed with HTTP {exc.code}: {url}") from exc
    except urllib.error.URLError as exc:
        raise FigforgeError(f"Download failed: {exc.reason}") from exc
    finally:
        partial.unlink(missing_ok=True)


def _load_state() -> Dict[str, Any]:
    try:
        with open(state_path(), encoding="utf-8") as handle:
            state = json.load(handle)
        return state if isinstance(state, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _save_state(state: Dict[str, Any]) -> None:
    path = state_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(state, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp_name = handle.name
    os.replace(temp_name, path)


def installed() -> Optional[Dict[str, Any]]:
    """Return the currently selected installation, if its file still exists."""
    state = _load_state()
    path = state.get("path")
    if not path or not Path(path).is_file():
        return None
    return state


def version_from_asset(name: str) -> str:
    match = APPIMAGE_RE.match(Path(name).name)
    if not match:
        raise FigforgeError(f"Unexpected AppImage asset name: {name!r}")
    return match.group(1)


def install(tag: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    """Download, checksum-verify and activate a released AppImage."""
    _require_linux()
    release = latest_release(tag)
    appimage, checksum_asset = _assets(release)
    name = Path(appimage["name"]).name
    version = version_from_asset(name)
    target_dir = data_dir() / "appimages"
    target = target_dir / name

    current = installed()
    if (
        not force
        and current
        and current.get("asset") == name
        and current.get("sha256")
        and Path(current["path"]).is_file()
    ):
        return dict(current)

    target_dir.mkdir(parents=True, exist_ok=True)
    download_dir = cache_dir() / "downloads"
    download_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = Path(tempfile.mkdtemp(prefix="figforge-", dir=download_dir))
    try:
        sums_file = temp_dir / "SHA256SUMS"
        appimage_file = temp_dir / name
        _download(checksum_asset["browser_download_url"], sums_file)
        sums = parse_sha256sums(sums_file.read_text(encoding="utf-8"))
        expected = sums.get(name)
        if not expected:
            raise FigforgeError(f"SHA256SUMS has no entry for {name}")

        _download(appimage["browser_download_url"], appimage_file)
        actual = sha256_file(appimage_file)
        if actual != expected:
            raise FigforgeError(
                f"Checksum mismatch for {name}: expected {expected}, got {actual}"
            )

        os.replace(appimage_file, target)
        target.chmod(0o755)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    state = {
        "tag": release.get("tag_name") or f"v{version}",
        "version": version,
        "asset": name,
        "path": str(target),
        "sha256": actual,
    }
    _save_state(state)
    return state


def launch(args: Iterable[str] = (), tag: Optional[str] = None) -> None:
    """Replace this process with the managed Figma Desktop AppImage."""
    state = installed()
    if tag or not state:
        state = install(tag=tag)
    binary = Path(state["path"])
    if not binary.is_file():
        raise FigforgeError("Installed AppImage is missing; run `figforge install`.")
    if not os.access(binary, os.X_OK):
        binary.chmod(0o755)
    os.execv(str(binary), [str(binary), *args])


def uninstall(keep_versions: bool = False) -> List[str]:
    """Remove the current installation. Returns paths that were removed."""
    state = _load_state()
    path = state.get("path")
    removed: List[str] = []
    if path and Path(path).is_file() and not keep_versions:
        Path(path).unlink()
        removed.append(path)
    state_path().unlink(missing_ok=True)
    return removed


def list_installed() -> List[str]:
    directory = data_dir() / "appimages"
    if not directory.is_dir():
        return []
    return sorted(
        path.name for path in directory.glob("figma-desktop-*-amd64.AppImage")
    )
