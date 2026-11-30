"""figforge-desktop: install and launch figforge's Figma Desktop on Linux."""

from .core import (
    FigforgeError,
    __version__,
    data_dir,
    install,
    installed,
    launch,
    latest_release,
    list_installed,
    uninstall,
)

__all__ = [
    "FigforgeError",
    "__version__",
    "data_dir",
    "install",
    "installed",
    "launch",
    "latest_release",
    "list_installed",
    "uninstall",
]
