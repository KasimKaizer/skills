#!/usr/bin/env python3
"""Build a standalone HTML walkthrough."""

from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

# Isolated Python omits the script directory. Load only the bundled siblings,
# never modules from the project being explained.
if __name__ == "__main__":
    sys.dont_write_bytecode = True
    if sys.flags.isolated or getattr(sys.flags, "safe_path", False):
        sys.path.insert(0, str(Path(__file__).resolve().parent))

import publication
from rendering import assemble


class Arguments(argparse.Namespace):
    # argparse populates the fields for the selected subcommand.
    command: str
    workspace: Path
    draft: Path
    output: Path
    external: bool
    auto: bool
    replace: bool


def command_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="See references/assembly.md for input formats and examples.",
    )
    commands = parser.add_subparsers(title="commands", dest="command", required=True)
    replace_help = "replace an existing file only if already authorized"
    for name, summary in (
        ("check", "Validate the structure of the walkthrough without writing a draft."),
        ("build", "Write a private HTML draft beside lesson.html."),
    ):
        cmd = commands.add_parser(name, help=summary, description=summary)
        cmd.add_argument(
            "workspace",
            type=Path,
            help="directory containing lesson.html and records.json",
        )
        if name == "build":
            cmd.epilog = (
                "An unedited, assembler-generated draft.html can be rebuilt in place. "
                "Lesson inputs cannot be overwritten."
            )
            cmd.add_argument(
                "--output",
                type=Path,
                required=True,
                help="destination .html file in the workspace",
            )
            cmd.add_argument("--replace", action="store_true", help=replace_help)
    publish_help = "Copy reviewed HTML unchanged."
    publish = commands.add_parser(
        "publish", help=publish_help, description=publish_help
    )
    publish.add_argument("draft", type=Path, help="HTML file to publish")
    publish.add_argument(
        "--output",
        required=True,
        type=Path,
        help="destination .html file in an existing directory",
    )
    publish.add_argument(
        "--external",
        action="store_true",
        help="allow a user-chosen destination outside the working directory",
    )
    mode = publish.add_mutually_exclusive_group()
    mode.add_argument(
        "--auto",
        action="store_true",
        help="add a suffix on collision for automatic names only",
    )
    mode.add_argument("--replace", action="store_true", help=replace_help)
    return parser


def main() -> None:
    parser = command_parser()
    args = parser.parse_args(namespace=Arguments())
    try:
        if args.command == "publish":
            output = publication.publish(
                args.draft,
                args.output,
                replace=args.replace,
                auto=args.auto,
                external=args.external,
            )
        else:
            data, inputs = assemble(args.workspace)
            if args.command == "check":
                print("Checked", args.workspace.resolve())
                return
            output = publication.write_draft(
                args.workspace, args.output, data, inputs, replace=args.replace
            )
        print(output.resolve())
    except RecursionError:
        parser.error("lesson.html or records.json: excessive nesting")
    except (ValueError, TypeError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
