"""Protect lesson inputs and publish reviewed HTML without overwriting it by default."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
from pathlib import Path

from records import require


def publish(
    draft: Path, output: Path, *, replace: bool, auto: bool, external: bool
) -> Path:
    require(
        draft.is_file() and not draft.is_symlink() and draft.suffix.lower() == ".html",
        "expected regular .html draft",
    )
    _publication_path(output, external)
    if replace and output.exists():
        # Protect draft and inputs without reopening the lesson at publication.
        require(
            not output.parent.samefile(draft.parent) and output.stat().st_nlink == 1,
            "publish cannot replace files beside the draft or hard links",
        )
    return _save(output, draft.read_bytes(), replace=replace, auto=auto)


def write_draft(
    workspace: Path, output: Path, data: bytes, inputs: set[str], *, replace: bool
) -> Path:
    require(
        output.parent.samefile(workspace)
        and output.name.lower() not in inputs
        and not (
            output.exists()
            and any(output.samefile(workspace / name) for name in inputs)
        ),
        "build beside lesson.html, never over a lesson input",
    )
    return _save(output, data, replace=replace, draft=True)


def _publication_path(output: Path, external: bool) -> None:
    root = Path.cwd().resolve()
    path = root / output
    require(
        ".." not in path.parts, f"{output}: use a direct path without symlinks or .."
    )
    # Aliases above the working directory are not redirects inside it. Find
    # the first matching directory so a later detour cannot hide a symlink.
    anchor = next(
        (
            parent
            for parent in reversed(path.parents)
            if parent.is_dir() and not parent.is_symlink() and parent.samefile(root)
        ),
        None,
    )
    for parent in path.parents:
        if parent == anchor:
            break
        if parent.is_symlink():
            system_alias = (
                sys.platform == "darwin"
                and parent in (Path("/var"), Path("/tmp"))
                and parent.resolve() == Path("/private") / parent.name
            )
            require(system_alias, f"{parent}: use a direct path without symlinks or ..")
    require(
        anchor is not None or external,
        f"{output}: publish from the repository root. Use --external only for an external path the user chose",
    )


def _destination(output: Path) -> None:
    require(
        output.suffix.lower() == ".html"
        and not output.is_symlink()
        and (not output.exists() or output.is_file()),
        f"{output}: expected regular .html output",
    )
    require(
        output.parent.is_dir() and not output.parent.is_symlink(),
        f"{output}: use an existing real parent directory",
    )


DRAFT_MARK = b"<!-- walkthrough:"


def _draft_bytes(data: bytes) -> bytes:
    # Recognize an unedited build, not authorship or approval.
    return data + DRAFT_MARK + hashlib.sha256(data).hexdigest().encode() + b" -->\n"


def _save(
    output: Path, data: bytes, *, replace: bool, auto: bool = False, draft: bool = False
) -> Path:
    _destination(output)
    if draft:
        if not replace and output.name.lower() == "draft.html" and output.exists():
            previous = output.read_bytes()
            replace = previous == _draft_bytes(previous.rpartition(DRAFT_MARK)[0])
        data = _draft_bytes(data)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as tmp:
            temporary = Path(tmp.name)
            tmp.write(data)
        if replace:
            os.replace(temporary, output)
            return output
        # Atomic create-if-absent: an existence check followed by rename races.
        candidate, number = output, 1
        while True:
            try:
                os.link(temporary, candidate)
                return candidate
            except FileExistsError:
                if not auto:
                    hint = (
                        "Choose another name"
                        if draft
                        else "For automatic names, use --auto"
                    )
                    raise ValueError(
                        f"{output}: already exists. {hint}. Use --replace only after user confirmation"
                    )
                number += 1
                candidate = output.with_name(f"{output.stem}-{number}{output.suffix}")
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
