"""Command-line interface for ``figforge``."""

from __future__ import annotations

import argparse
import sys
from typing import Optional, Sequence

from . import __version__
from .core import (
    FigforgeError,
    data_dir,
    install,
    installed,
    launch,
    list_installed,
    uninstall,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="figforge",
        description=(
            "Install and launch current Figma Desktop builds on Linux. "
            "Binaries come from mhdztr/figforge GitHub Releases and are "
            "verified against the published SHA256SUMS."
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="command")

    install_cmd = sub.add_parser(
        "install", help="download, verify and activate an AppImage"
    )
    install_cmd.add_argument(
        "--tag",
        metavar="TAG",
        help="exact release tag (e.g. v126.12.8); default: latest release",
    )
    install_cmd.add_argument(
        "--force",
        action="store_true",
        help="re-download and verify even if this version is already active",
    )

    launch_cmd = sub.add_parser(
        "launch", help="install if needed, then run Figma Desktop"
    )
    launch_cmd.add_argument(
        "--tag", metavar="TAG", help="exact release tag to launch"
    )
    launch_cmd.add_argument(
        "args",
        nargs=argparse.REMAINDER,
        help="arguments forwarded to Figma Desktop (e.g. a .fig file)",
    )

    sub.add_parser("status", help="show the active installation")
    sub.add_parser("list", help="list locally stored AppImages")

    uninstall_cmd = sub.add_parser(
        "uninstall", help="remove the active installation"
    )
    uninstall_cmd.add_argument(
        "--keep-versions",
        action="store_true",
        help="remove the state file but keep downloaded AppImages",
    )

    return parser


def _print_state(state: dict) -> None:
    print(f"Version:  {state.get('version', 'unknown')}")
    print(f"Release:  {state.get('tag', 'unknown')}")
    print(f"Path:     {state.get('path', 'unknown')}")
    print(f"SHA-256:  {state.get('sha256', 'unknown')}")


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "install":
            state = install(tag=args.tag, force=args.force)
            _print_state(state)
            print(f"Installed Figma Desktop {state['version']}.")
        elif args.command == "launch":
            launch(args=args.args, tag=args.tag)
        elif args.command == "status":
            state = installed()
            if not state:
                print("No active installation. Run `figforge install` first.")
                return 1
            _print_state(state)
        elif args.command == "list":
            images = list_installed()
            print(f"Data directory: {data_dir()}")
            if images:
                for image in images:
                    print(f"  {image}")
            else:
                print("  (none)")
        elif args.command == "uninstall":
            removed = uninstall(keep_versions=args.keep_versions)
            for path in removed:
                print(f"Removed {path}")
            print("Active installation cleared.")
        else:
            parser.print_help()
    except FigforgeError as exc:
        print(f"figforge: error: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nfigforge: interrupted", file=sys.stderr)
        return 130
    return 0


def main_figma(argv: Optional[Sequence[str]] = None) -> int:
    """Compatibility entry point that behaves like ``figforge launch``."""
    parser = argparse.ArgumentParser(
        prog="figma-desktop",
        description="Launch the managed Figma Desktop AppImage.",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "args", nargs=argparse.REMAINDER, help="arguments for Figma Desktop"
    )
    args = parser.parse_args(argv)
    try:
        launch(args=args.args)
    except FigforgeError as exc:
        print(f"figma-desktop: error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
