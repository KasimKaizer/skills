"""Embed verified assets, sandboxed demos, and the scripts allowed by the page policy."""

from __future__ import annotations

import base64
import hashlib
import json
import re
from html import escape
from pathlib import Path

from records import demo_filenames, local, read, require

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def _script_hash(script: str) -> str:
    digest = hashlib.sha256(script.encode()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def _assets() -> dict[str, str]:
    styles: list[str] = []
    licenses: list[str] = []
    for name, family, digest in (
        (
            "inter",
            "Inter",
            "7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90",
        ),
        (
            "jetbrains-mono",
            "JetBrains",
            "18be452724bfdc236c074ca94a249a7f41a86752c7d04ab258ce9ed5651f6a7e",
        ),
    ):
        file = ASSETS / (name + ".woff2")
        font = local(file).read_bytes()
        require(
            hashlib.sha256(font).hexdigest() == digest,
            f"{file}: damaged or unexpected font",
        )
        data = base64.b64encode(font).decode()
        styles.append(
            f"@font-face{{font-family:{family};font-weight:100 800;"
            f"font-display:swap;src:url(data:font/woff2;base64,{data})}}"
        )
        notice = read(ASSETS / (name + ".LICENSE"))
        licenses.append(f"<pre>{escape(notice)}</pre>")
    styles.append(read(ASSETS / "theme.css"))
    styles.append(read(ASSETS / "styles.css"))
    script = read(ASSETS / "interactions.js")
    return {
        "styles": "\n".join(styles),
        "licenses": "".join(licenses),
        "script": script,
        "policy": _script_hash(script),
    }


class PageAssets:
    """Keep the script hashes for one page with the code that embeds them."""

    def __init__(self, workspace: Path) -> None:
        self._workspace = workspace
        self._demo_hashes: list[str] = []

    def demo_document(self, key: str, bindings: dict[str, str]) -> str:
        values = escape(json.dumps(bindings, sort_keys=True))
        html_name, script_name = demo_filenames(key)
        fragment = read(self._workspace / html_name)
        script = read(self._workspace / script_name)
        require(
            not re.search(r"</script", script, re.IGNORECASE),
            f"{script_name}: unsafe script end",
        )
        resize = read(ASSETS / "frame.js")
        self._demo_hashes.extend([_script_hash(resize), _script_hash(script)])
        return (
            f'<!doctype html><meta charset="utf-8"><style>{read(ASSETS / "theme.css")}'
            "body{margin:0;display:flow-root;color:var(--ink);font:16px system-ui}</style>"
            "<style>body:has(#wt-static) :is(button,input,select)"
            "{interactivity:inert;pointer-events:none;opacity:.7}</style>"
            f'<body data-values="{values}"><small id="wt-static" '
            f'style="color:var(--muted);display:block">Static example</small>{fragment}'
            f"<script>{script}</script><script>{resize}</script>"
        )

    def page(self, *, title: str, lesson: str, contents: str, index: str) -> str:
        fields = {
            "title": escape(title),
            "lesson": lesson,
            "contents": contents,
            "index": index,
        }
        fields.update(_assets())
        if self._demo_hashes:
            fields["policy"] += (
                " " + " ".join(dict.fromkeys(self._demo_hashes)) + "; frame-src 'self'"
            )
        template = read(ASSETS / "template.html")
        tokens = re.findall(r"@@(\w+)@@", template)
        for token in tokens:
            require(token in fields, f"template.html: unknown slot {token}")
        for token in fields:
            require(
                tokens.count(token) == (2 if token == "title" else 1),
                f"template.html: missing or duplicate {token}",
            )
        require(
            "@@" not in re.sub(r"@@\w+@@", "", template),
            "template.html: malformed slot",
        )
        return re.sub(r"@@(\w+)@@", lambda m: fields[m[1]], template)
