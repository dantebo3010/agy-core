"""Minimal external CLI plugin for AGY Core (`agy_core.plugins` entry point)."""
from __future__ import annotations


def register_subparsers(subparsers) -> None:
    """Register a custom `agy-gatekeeper hello` subcommand."""
    parser = subparsers.add_parser(
        "hello",
        help="Minimal external plugin example command",
    )
    parser.add_argument(
        "--name",
        default="Builder",
        help="Name to greet",
    )


def dispatch(action: str, args, gk, argv=None, parser=None):
    """Handle `agy-gatekeeper hello` when selected."""
    if action != "hello":
        return None
    print(f"👋 Hello, {args.name}! Loaded via agy_core.plugins entry_points.")
    return 0
