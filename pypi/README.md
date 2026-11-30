# figforge-desktop

`figforge-desktop` installs and launches current [figforge](https://github.com/mhdztr/figforge)
builds of **Figma Desktop** on Linux x86_64.

This package contains only a small, dependency-free Python downloader/launcher.
The actual Figma Desktop binary is **not** bundled or redistributed here: it is
downloaded from [GitHub Releases](https://github.com/mhdztr/figforge/releases)
and verified against the published `SHA256SUMS` before it is activated.

> **Note:** figforge is a build-tooling project. Figma Desktop is proprietary
> software owned by Figma, Inc.; use of the downloaded application is governed
> by [Figma's Terms of Service](https://www.figma.com/tos/). See
> [ATTRIBUTION.md](https://github.com/mhdztr/figforge/blob/master/ATTRIBUTION.md)
> for license continuity and upstream credit.

## Install

```sh
python3 -m pip install figforge-desktop
```

## Usage

```sh
figforge install                # download + verify the latest AppImage
figforge status                 # show the active version and checksum
figforge launch path/to/file.fig
figforge list                   # locally stored AppImages
figforge uninstall
```

The `figma-desktop` command is an alias for `figforge launch`.

Files live under `${XDG_DATA_HOME:-~/.local/share}/figforge` and downloads are
staged under `${XDG_CACHE_HOME:-~/.cache}/figforge`. Set `FIGFORGE_API_BASE` to
point at a different GitHub API endpoint (for testing or a fork).

## Why a wrapper instead of bundling the binary?

- PyPI has a file-size limit and is not a good host for a 115 MB AppImage.
- GitHub Releases already publish AppImage, deb, rpm and `SHA256SUMS` together.
- Verifying the checksum at install time makes tampering or truncated
  downloads fail loudly.
- Updates arrive as soon as a release is published, without republishing the
  Python package.

## Requirements

- Linux x86_64
- Python 3.9+
- FUSE (for running the AppImage), as required by the distribution
