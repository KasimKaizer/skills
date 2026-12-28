"""Validate lesson records and resolve references to shared text and source lines."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TypedDict


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def demo_filenames(key: str) -> tuple[str, str]:
    return f"{key}.html", f"{key}.js"


def local(path: Path) -> Path:
    require(path.is_file() and not path.is_symlink(), f"{path}: need a local file")
    return path


def read(path: Path) -> str:
    return string(local(path).read_text(encoding="utf-8"), str(path))


def _unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        require(key not in result, f"records.json: duplicate {key}")
        result[key] = value
    return result


def string(value: object, where: str, *, literal: bool = False) -> str:
    if (
        not isinstance(value, str)
        or not (value if literal else value.strip())
        or "\0" in value
    ):
        raise ValueError(f"{where}: expected nonempty text without NUL")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{where}: invalid Unicode at character {exc.start}") from exc
    return value


def record_object(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise TypeError(f"{where}: expected object")
    # JSON objects already have string keys (and unique() checks for duplicates).
    return value


def record_array(value: object, message: str) -> list[object]:
    if not isinstance(value, list):
        raise TypeError(message)
    return value


def fields(
    value: object, where: str, required: str, optional: str = ""
) -> dict[str, object]:
    obj = record_object(value, where)
    for name in required.split():
        require(name in obj, f"{where}: missing {name}")
    allowed = required.split() + optional.split()
    for name in obj:
        require(name in allowed, f"{where}: unexpected {name}")
    return obj


class Facts:
    """Resolve author references to plain text. Escape once at the output boundary."""

    def __init__(self, values: dict[str, object], terms: dict[str, object]) -> None:
        self.text: dict[str, str] = {}
        self.used: set[str] = set()
        for key, value in values.items():
            self.text[key] = string(value, key)
        for key, raw in terms.items():
            term = fields(raw, key, "label definition")
            self.text[key] = string(term["label"], key + ".label")
            self.text[key + ".definition"] = string(
                term["definition"], key + ".definition"
            )

    def get(self, key: str, where: str) -> str:
        require(key in self.text, f"{where}: unknown value {key}")
        self.used.add(key.split(".")[0])
        return self.text[key]

    def resolve(self, item: object, where: str) -> str:
        items: list[object] = item if isinstance(item, list) else [item]
        parts: list[str] = []
        for part in items:
            if isinstance(part, dict):
                ref = fields(part, where, "value")
                parts.append(self.get(string(ref["value"], where), where))
            else:
                parts.append(string(part, where, literal=True))
        return string("".join(parts), where)


class Source(TypedDict):
    path: str
    start: int
    end: int
    revision: str
    redacted: bool
    text: str


LineRange = tuple[str, int, int]


def line_range(spec: str) -> LineRange | None:
    match = re.fullmatch(r"([a-z][a-z0-9-]*):(\d+)(?:-(\d+))?", spec)
    if match is None:
        return None
    try:
        return match[1], int(match[2]), int(match[3] or match[2])
    except ValueError:  # A line number can exceed the Python integer string limit.
        return None


def execution_ranges(
    raw: object, context: list[LineRange], where: str
) -> list[LineRange]:
    entries = record_array(raw, f"{where}: expected an array of source ranges")
    require(entries, f"{where}: expected at least one range")
    spans: dict[LineRange, None] = {}
    for i, entry in enumerate(entries):
        item = f"{where}[{i}]"
        spec = string(entry, item)
        span = line_range(spec)
        if span is None:
            raise ValueError(
                f"{item}: expected source:line or source:first-last, got {spec}"
            )
        src, lo, hi = span
        require(
            any(
                src == source and first <= lo <= hi <= last
                for source, first, last in context
            ),
            f"{item}: range {spec} must be within an associated node range",
        )
        require(span not in spans, f"{item}: duplicate range {spec}")
        spans[span] = None
    return list(spans)


def register(ids: dict[str, str], key: str, kind: str) -> None:
    require(
        re.fullmatch("[a-z][a-z0-9-]*", key) and not key.startswith("wt-"),
        f"{kind}: invalid or reserved ID {key}",
    )
    require(key not in ids, f"{kind}: duplicate ID {key}")
    ids[key] = kind


def _source(key: str, entry: object) -> Source:
    source = fields(entry, key, "path start end revision redacted text")
    path = string(source["path"], key + ".path")
    require(
        not any(part in ("", ".", "..") for part in path.split("/"))
        and "\\" not in path
        and not re.match("[a-zA-Z]:", path),
        f"{key}.path: expected repository-relative path",
    )
    revision = string(source["revision"], key + ".revision")
    redacted = source["redacted"]
    if type(redacted) is not bool:
        raise ValueError(f"{key}.redacted: expected boolean")
    text = string(source["text"], key + ".text", literal=True)
    start, end = source["start"], source["end"]
    if (
        type(start) is not int
        or type(end) is not int
        or not 0 < start <= end
        or end - start != text.removesuffix("\n").count("\n")
    ):
        raise ValueError(f"{key}: start/end must match excerpt lines")
    return Source(
        path=path, start=start, end=end, revision=revision, redacted=redacted, text=text
    )


class Records:
    """Index records by ID and track which ones the lesson consumes."""

    def __init__(self, workspace: Path) -> None:
        raw: object = json.loads(
            read(workspace / "records.json"), object_pairs_hook=_unique
        )
        kinds = "values terms quizzes sources traces comparisons demos"
        data = fields(raw, "records.json", "title quizzes", kinds)
        self.title: str = string(data["title"], "title")
        self._used: set[str] = set()
        self.kinds: dict[str, str] = {}
        self.groups: dict[str, dict[str, object]] = {}
        for kind in kinds.split():
            group = record_object(data.get(kind, {}), kind)
            self.groups[kind] = group
            if kind == "quizzes":
                require(group, "quizzes: supply at least one question")
            for key in group:
                register(self.kinds, key, kind)
        self.facts: Facts = Facts(self.groups["values"], self.groups["terms"])
        self.sources: dict[str, Source] = {
            key: _source(key, entry) for key, entry in self.groups["sources"].items()
        }

    def take_block(self, key: str) -> tuple[str, object]:
        require(key in self.kinds, f"slot: unknown record {key}")
        kind = self.kinds[key]
        require(key not in self._used, f"slot: duplicate {key}")
        self._used.add(key)
        return kind, self.groups[kind][key]

    def check_usage(self) -> None:
        for key in self.kinds:
            if key not in self._used and key not in self.facts.used:
                if key in self.facts.text:
                    raise ValueError(
                        f"{key}: unused value or term; reference it or remove it"
                    )
                raise ValueError(f"{key}: missing slot")

    def input_names(self) -> set[str]:
        inputs = {"lesson.html", "records.json"}
        for key in self.groups["demos"]:
            inputs.update(demo_filenames(key))
        return inputs
