#!/usr/bin/env python3
"""Build one portable walkthrough from an authored fragment and inert records."""
from __future__ import annotations

import argparse
import base64
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import tempfile
from typing import TypedDict
import xml.etree.ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def local(path: Path) -> Path:
    require(path.is_file() and not path.is_symlink(), f"{path}: need a local file")
    return path


def read(path: Path) -> str:
    return string(local(path).read_text(encoding="utf-8"), str(path))


def script_hash(script: str) -> str:
    digest = hashlib.sha256(script.encode()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def assets() -> dict[str, str]:
    styles: list[str] = []
    licenses: list[str] = []
    for name, family, digest in (
        ("inter", "Inter", "7607354f1c7c3affaa83d5efbc70b35528d5f4a9d2976f5537c21a5ffc9caa90"),
        ("jetbrains-mono", "JetBrains", "18be452724bfdc236c074ca94a249a7f41a86752c7d04ab258ce9ed5651f6a7e"),
    ):
        file = ASSETS / (name + ".woff2")
        font = local(file).read_bytes()
        require(hashlib.sha256(font).hexdigest() == digest, f"{file}: damaged or unexpected font")
        data = base64.b64encode(font).decode()
        styles.append(f"@font-face{{font-family:{family};font-weight:100 800;"
                      f"font-display:swap;src:url(data:font/woff2;base64,{data})}}")
        notice = read(ASSETS / (name + ".LICENSE"))
        licenses.append(f"<pre>{escape(notice)}</pre>")
    styles.append(read(ASSETS / "theme.css"))
    styles.append(read(ASSETS / "styles.css"))
    script = read(ASSETS / "interactions.js")
    return dict(styles="\n".join(styles), licenses="".join(licenses), script=script,
                policy=script_hash(script))


def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        require(key not in result, f"records.json: duplicate {key}")
        result[key] = value
    return result


def string(value: object, where: str, *, literal: bool = False) -> str:
    if not isinstance(value, str) or not (value if literal else value.strip()) or "\0" in value:
        raise ValueError(f"{where}: expected nonempty text without NUL")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError(f"{where}: invalid Unicode at character {exc.start}") from exc
    return value


def record_object(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected object")
    # JSON objects already have string keys (and unique() checks for duplicates).
    return value


def record_array(value: object, message: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(message)
    return value


def fields(value: object, where: str, required: str, optional: str = "") -> dict[str, object]:
    obj = record_object(value, where)
    for name in required.split():
        require(name in obj, f"{where}: missing {name}")
    allowed = required.split() + optional.split()
    for name in obj:
        require(name in allowed, f"{where}: unexpected {name}")
    return obj


# Catch author errors, not a sanitizer. Target data never enters this parser.
TAGS = set("""section h2 h3 h4 p b i strong em span div a ul ol li code pre samp kbd
small sup sub mark blockquote dl dt dd aside figure figcaption details summary
table caption thead tbody tr th td br hr svg g path rect ellipse circle line
polygon polyline text tspan title desc defs marker button slot""".split())
ATTRS = set("""id class title lang dir aria-label aria-hidden tabindex scope colspan rowspan
viewBox width height fill stroke stroke-width stroke-dasharray stroke-linecap
stroke-linejoin d points x y rx ry x1 x2 y1 y2 r cx cy transform text-anchor
dominant-baseline marker-end marker-start markerWidth markerHeight refX refY orient""".split())


ROLES: tuple[str, ...] = tuple("img group note region presentation list listitem".split())
TABLE_CHILDREN = {
    "table": {"caption", "thead", "tbody", "tr"},
    "thead": {"tr"}, "tbody": {"tr"}, "tr": {"td", "th"},
}
TABLE_PARTS: set[str] = set.union(*TABLE_CHILDREN.values())


def check_tree(parent: ET.Element[str], ancestors: tuple[str, ...] = ()) -> None:
    # Reject shapes the HTML parser would discard or reparent.
    for node in parent:
        tag = node.tag
        where = f"lesson.html: invalid nesting of <{tag}> in <{parent.tag}>"
        if tag in TABLE_PARTS or parent.tag in TABLE_CHILDREN:
            require(tag in TABLE_CHILDREN.get(parent.tag, ()), where)
        if tag in ("a", "button"):
            require(not {"a", "button"}.intersection(ancestors), where)
        if "p" in ancestors:
            require(tag not in "p section h2 h3 h4 div ul ol li pre blockquote dl dt dd aside figure figcaption details table hr".split(), where)
        check_tree(node, ancestors + (tag,))


def link(target: str, label: str) -> str:
    return f'<a href="#{target}">{escape(label)}</a>'


# Lightweight lexical cues, not language parsing. Never normalize source tokens.
TOKEN: re.Pattern[str] = re.compile(r"""(?P<comment>\#.*|//.*)|(?P<literal>"[^"]*"|'[^']*'|\b\d+\b)"""
                   r"|(?P<keyword>\b(?:def|if|return|else|for|while|in|break|continue|"
                   r"from|import|try|except|raise|function|const|let|var|class|async|await|"
                   r"func|fn|pub|type|struct|SELECT|FROM|WHERE|JOIN|ON)\b)")


def highlight(line: str) -> str:
    result: list[str] = []
    start = 0
    for match in TOKEN.finditer(line):
        result.append(escape(line[start:match.start()]))
        result.append(f'<span class="{match.lastgroup}">{escape(match[0])}</span>')
        start = match.end()
    result.append(escape(line[start:]))
    return "".join(result).replace("\r", "&#13;")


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
            self.text[key + ".definition"] = string(term["definition"], key + ".definition")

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


class Lesson:
    def __init__(self, workspace: Path) -> None:
        fragment = read(workspace / "lesson.html")
        require(not re.search(r"@@\w+@@", fragment), "lesson.html: unresolved template token")
        try:
            self.root: ET.Element[str] = ET.fromstring("<article>" + fragment + "</article>")
        except ET.ParseError as exc:
            raise ValueError(f"lesson.html (XML fragment): {exc}") from exc
        raw: object = json.loads(read(workspace / "records.json"), object_pairs_hook=unique)
        self.workspace: Path = workspace
        self.demo_hashes: list[str] = []
        kinds = "values terms quizzes sources traces comparisons demos"
        data = fields(raw, "records.json", "title quizzes", kinds)
        self.title: str = string(data["title"], "title")
        self.index: list[str] = []
        self.used: set[str] = set()
        self.ids: dict[str, str] = {}
        self.kinds: dict[str, str] = {}
        self.groups: dict[str, dict[str, object]] = {}
        for kind in kinds.split():
            group = record_object(data.get(kind, {}), kind)
            self.groups[kind] = group
            if kind == "quizzes":
                require(5 <= len(group) <= 10, "quizzes: supply 5–10 questions")
            for key in group:
                self.register(key, kind)
                self.kinds[key] = kind
        self.facts: Facts = Facts(self.groups["values"], self.groups["terms"])
        self.lines: dict[str, tuple[str, int, int]] = {}
        self.sources: dict[str, Source] = {}
        for key, entry in self.groups["sources"].items():
            source = fields(entry, key, "path start end revision redacted text")
            path = string(source["path"], key + ".path")
            require(not any(part in ("", ".", "..") for part in path.split("/"))
                    and "\\" not in path and not re.match("[a-zA-Z]:", path),
                    f"{key}.path: expected repository-relative path")
            revision = string(source["revision"], key + ".revision")
            redacted = source["redacted"]
            if type(redacted) is not bool:
                raise ValueError(f"{key}.redacted: expected boolean")
            text = string(source["text"], key + ".text", literal=True)
            start, end = source["start"], source["end"]
            if (type(start) is not int or type(end) is not int or not 0 < start <= end
                    or end - start != text.removesuffix("\n").count("\n")):
                raise ValueError(f"{key}: start/end must match excerpt lines")
            self.sources[key] = Source(path=path, start=start, end=end, revision=revision,
                                       redacted=redacted, text=text)
        for node in self.root.iter():
            if "id" in node.attrib:
                self.register(node.attrib["id"], node.tag)
        require(self.root.findall("section"), "lesson.html: need a top-level section")
        for section in self.root.findall("section"):
            key = section.get("id")
            heading = section.find("h2")
            if not key or heading is None or len(heading):
                raise ValueError("section: supply id and plain h2")
            string(heading.text, key + ".h2")
        check_tree(self.root)
        for node in list(self.root.iter())[1:]:
            self.validate_tag(node)

    def register(self, key: str, kind: str) -> None:
        require(re.fullmatch("[a-z][a-z0-9-]*", key) and not key.startswith("wt-"),
                f"{kind}: invalid or reserved ID {key}")
        require(key not in self.ids, f"{kind}: duplicate ID {key}")
        self.ids[key] = kind

    def validate_tag(self, node: ET.Element[str]) -> None:
        tag = node.tag
        where = f"lesson.html <{tag}>"
        require(tag in TAGS, f"{where}: unsupported element")
        for name, value in node.items():
            if name == "href" and tag == "a":
                if value.startswith("#"):
                    require(value in ("#wt-start", "#wt-review") or
                            (value[1:] in self.ids and self.ids[value[1:]] not in ("values", "terms")),
                            f"{where} href: unknown target {value}")
                else:
                    require(re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[^\s\\]*)?", value),
                            f"{where}: expected #id or https href")
            elif name == "role":
                require(value in ROLES,
                        f"{where}: invalid role {value}")
            elif (tag, name) in (("slot", "ref"), ("button", "data-lines")):
                continue
            else:
                require(name in ATTRS, f"{where}: unsupported attribute {name}")
                if "url(" in value.lower():
                    match = re.fullmatch(r"url\(#([a-z0-9-]+)\)", value)
                    require(match and self.ids.get(match[1]) == "marker",
                            f"{where}: invalid local marker {value}")
        if tag in ("slot", "br", "hr"):
            require(not len(node) and not node.text, f"{where}: must be empty")
        if tag == "slot":
            require(set(node.keys()) == {"ref"}, f"{where}: expected ref only")
        if tag == "button":
            key = node.get("id")
            spec = node.get("data-lines", "")
            match = re.fullmatch(r"([a-z][a-z0-9-]*):(\d+)(?:-(\d+))?", spec)
            if not key or match is None:
                raise ValueError(f"{where}: need id and data-lines=source:first-last, got {spec}")
            source = self.sources.get(match[1])
            lo, hi = int(match[2]), int(match[3] or match[2])
            require(source is not None and source["start"] <= lo <= hi <= source["end"],
                    f"{where}: invalid range {spec}")
            self.lines[key] = (match[1], lo, hi)

    def value(self, item: object, where: str) -> str:
        return escape(self.facts.resolve(item, where))

    def source(self, key: str) -> str:
        source = self.sources[key]
        first = source["start"]
        name = f'{escape(source["path"])}:{first}–{source["end"]}'
        status = " · redacted" if source["redacted"] else ""
        rows = []
        lines = source["text"].removesuffix("\n").split("\n")
        for number, line in enumerate(lines, first):
            targets = [node for node, (src, lo, hi) in self.lines.items()
                       if src == key and lo <= number <= hi]
            refs = " ".join(targets)
            rows.append(f'<span class="line" id="wt-line-{key}-{number}" data-number="{number}" data-nodes="{refs}">'
                        f'{highlight(line)}</span>')
        code = "\n".join(rows) + ("\n" if source["text"].endswith("\n") else "")
        return (f'<div id="{key}" class="source"><div>{name} · '
                f'{escape(source["revision"])}{status}</div>'
                f'<pre tabindex="0"><code>{code}</code></pre></div>')

    def trace(self, key: str, record: object) -> str:
        trace = fields(record, key, "kind steps")
        kind = trace["kind"]
        if not isinstance(kind, str) or kind not in ("recorded run", "reconstruction", "bounded simulation"):
            raise ValueError(f"{key}: unknown trace kind")
        step_error = f"{key}: need at least one step"
        entries = record_array(trace["steps"], step_error)
        require(entries, step_error)
        cards: list[str] = []
        steps: list[dict[str, object]] = []
        operations: list[str] = []
        for i, entry in enumerate(entries):
            where = f"{key}.steps[{i}]"
            step = fields(entry, where, "nodes operation input before after output")
            steps.append(step)
            operations.append(self.value(step["operation"], where + ".operation"))
        operations.append("Done")
        for i, step in enumerate(steps):
            where = f"{key}.steps[{i}]"
            node_error = f"{where}: need diagram nodes"
            nodes = record_array(step["nodes"], node_error)
            require(nodes, node_error)
            sources: dict[str, str] = {}
            for raw_node in nodes:
                node = string(raw_node, where)
                require(node in self.lines, f"{where}: unknown node {node}")
                require(node not in sources, f"{where}: duplicate node {node}")
                src, lo, hi = self.lines[node]
                suffix = str(lo) if lo == hi else f"{lo}–{hi}"
                sources[node] = link(f"wt-line-{src}-{lo}", f'{self.sources[src]["path"]}:{suffix}')
            terms = "".join(f'<div><dt>{field.title()}</dt><dd>'
                            f'{self.value(step[field], where+"."+field)}</dd></div>'
                            for field in ("input", "before", "after", "output"))
            op = operations[i]
            terms += f"<div><dt>Next operation</dt><dd>{operations[i+1]}</dd></div>"
            cards.append(f'<div class="step" data-nodes="{" ".join(sources)}">'
                         f'<strong>{i+1}/{len(steps)} · {op}</strong><dl>{terms}</dl>'
                         + " · ".join(sources.values()) + '</div>')
        return (f'<div class="trace" data-trace id="{key}"><div class="kind">{kind}</div>'
                '<div class="controls" hidden><button>Previous</button><button>Next</button>'
                '<button>Reset</button></div><div aria-live="polite">'
                + "".join(cards) + '</div></div>')

    def quiz(self, key: str, record: object) -> str:
        quiz = fields(record, key, "prompt options")
        prompt = self.facts.resolve(quiz["prompt"], key + ".prompt")
        options_error = f"{key}: need multiple options"
        choices = record_array(quiz["options"], options_error)
        require(len(choices) >= 2, options_error)
        labels: set[str] = set()
        options: list[str] = []
        correct_count = 0
        for i, choice in enumerate(choices):
            where = f"{key}.options[{i}]"
            option = fields(choice, where, "label feedback link correct")
            label = self.value(option["label"], where + ".label")
            feedback = self.value(option["feedback"], where + ".feedback")
            require(label.strip() not in labels, f"{key}: duplicate labels")
            labels.add(label.strip())
            section = string(option["link"], where + ".link")
            correct = option["correct"]
            if type(correct) is not bool:
                raise ValueError(f"{where}.correct: expected boolean")
            require(self.ids.get(section) == "section", f"{where}.link: need a section")
            correct_count += correct
            answer, tone = ("Correct", "ok") if correct else ("Try again", "error")
            options.append(
                f'<div><details><summary>{label}</summary>'
                f'<p><strong class="{tone}">{answer}.</strong> {feedback} '
                f'{link(section, "Explanation")}</p></details></div>')
        require(correct_count == 1, f"{key}: need one correct option")
        self.index.append(f'<li>{link(key, prompt)}</li>')
        return (f'<fieldset class="quiz" data-quiz id="{key}"><legend><span>Practice {len(self.index):02d}</span>{escape(prompt)}</legend>'
                + "".join(options) + '</fieldset>')

    def comparison(self, key: str, record: object) -> str:
        comparison = fields(record, key, "rows", "columns")
        columns_error = f"{key}.columns: need 3 labels"
        columns = record_array(comparison.get("columns", ["Item", "Before", "After"]), columns_error)
        require(len(columns) == 3, columns_error)
        headers = "".join(f'<th scope="col">{self.value(col, key+".columns")}</th>'
                          for col in columns)
        rows_error = f"{key}: expected comparison rows"
        rows = record_array(comparison["rows"], rows_error)
        require(rows, rows_error)
        body: list[str] = []
        for i, entry in enumerate(rows):
            where = f"{key}.rows[{i}]"
            row = fields(entry, where, "label before after")
            label, before, after = (self.value(row[name], where + "." + name)
                                    for name in ("label", "before", "after"))
            change = '<span class="changed"> (different)</span>' if before != after else ""
            body.append(f'<tr><th scope="row">{label}</th><td>{before}</td>'
                        f'<td>{after}{change}</td></tr>')
        return (f'<table id="{key}" class="compare"><thead><tr>{headers}'
                '</tr></thead><tbody>' + "".join(body) + '</tbody></table>')

    def demo(self, key: str, record: object) -> str:
        demo = fields(record, key, "title", "values")
        title = self.value(demo["title"], key + ".title")
        where = key + ".values"
        references = record_array(demo.get("values", []), f"{where}: expected list of IDs")
        names = (string(item, where) for item in references)
        bindings = {name: self.facts.get(name, where) for name in names}
        values = escape(json.dumps(bindings, sort_keys=True))
        fragment = read(self.workspace / (key + ".html"))
        script = read(self.workspace / (key + ".js"))
        require(not re.search(r"</script", script, re.I), f"{key}.js: unsafe script end")
        resize = read(ASSETS / "frame.js")
        self.demo_hashes.extend([script_hash(resize), script_hash(script)])
        document = (f'<!doctype html><meta charset="utf-8"><style>{read(ASSETS / "theme.css")}'
                    'body{margin:0;display:flow-root;color:var(--ink);font:16px system-ui}</style>'
                    '<style>body:has(#wt-static) :is(button,input,select)'
                    '{interactivity:inert;pointer-events:none;opacity:.7}</style>'
                    f'<body data-values="{values}"><small id="wt-static" '
                    f'style="color:var(--muted);display:block">Static example</small>{fragment}'
                    f'<script>{script}</script><script>{resize}</script>')
        return (f'<iframe id="{key}" title="{title}" sandbox="allow-scripts" '
                f'srcdoc="{escape(document)}"></iframe>')

    def slot(self, key: str) -> str:
        if key in self.facts.text:
            return escape(self.facts.get(key, "slot"))
        require(key in self.kinds, f"slot: unknown record {key}")
        kind = self.kinds[key]
        require(key not in self.used, f"slot: duplicate {key}")
        self.used.add(key)
        if kind == "sources":
            return self.source(key)
        render = {"traces": self.trace, "quizzes": self.quiz,
                  "comparisons": self.comparison, "demos": self.demo}
        return render[kind](key, self.groups[kind][key])

    def render(self, node: ET.Element[str]) -> str:
        if node.tag == "slot":
            return self.slot(node.attrib["ref"])
        attrs = "".join(f' {name}="{escape(value)}"' for name, value in node.items())
        if node.tag == "button":
            attrs += " disabled"
        if node.tag in ("br", "hr"):
            return f'<{node.tag}{attrs}>'
        children = "".join(self.render(child) + escape(child.tail or "") for child in node)
        return f'<{node.tag}{attrs}>{escape(node.text or "")}{children}</{node.tag}>'

    def assemble(self) -> str:
        lesson = self.render(self.root)
        for key in self.kinds:
            require(key in self.used or key in self.facts.used, f"{key}: missing slot")
        contents = [link(s.attrib["id"], s.findtext("h2", "")) for s in self.root.findall("section")]
        contents.append(link("wt-review", "Review"))
        fields = dict(title=escape(self.title), lesson=lesson,
                      contents=" ".join(contents), index="".join(self.index))
        fields.update(assets())
        if self.demo_hashes:
            fields["policy"] += " " + " ".join(dict.fromkeys(self.demo_hashes)) + "; frame-src 'self'"
        template = read(ASSETS / "template.html")
        tokens = re.findall(r"@@(\w+)@@", template)
        for token in tokens:
            require(token in fields, f"template.html: unknown slot {token}")
        for token in fields:
            require(tokens.count(token) == (2 if token == "title" else 1),
                    f"template.html: missing or duplicate {token}")
        require("@@" not in re.sub(r"@@\w+@@", "", template), "template.html: malformed slot")
        return re.sub(r"@@(\w+)@@", lambda m: fields[m[1]], template)


def inside_repository(output: Path) -> None:
    # The caller chooses the root by running publish there. Stop at its identity:
    # aliases above it (e.g. macOS /var) are not redirects inside the repository.
    root = Path.cwd().resolve()
    for parent in (root / output).parents:
        require(not parent.is_symlink() and parent.name != "..",
                f"{parent}: use a direct path without symlinks or ..")
        if parent.samefile(root):
            return
    raise ValueError(f"{output}: publish inside the working directory or use --external")


def destination(output: Path) -> None:
    require(output.suffix.lower() == ".html" and not output.is_symlink()
            and (not output.exists() or output.is_file()),
            f"{output}: expected regular .html output")
    require(output.parent.is_dir() and not output.parent.is_symlink(),
            f"{output}: use an existing real parent directory")


DRAFT_MARK = b"<!-- walkthrough:"


def draft_bytes(data: bytes) -> bytes:
    # Recognize an unedited build, not authorship or approval.
    return data + DRAFT_MARK + hashlib.sha256(data).hexdigest().encode() + b" -->\n"


def save(output: Path, data: bytes, replace: bool = False, auto: bool = False,
         draft: bool = False) -> Path:
    destination(output)
    if draft:
        if not replace and output.name.lower() == "draft.html" and output.exists():
            previous = output.read_bytes()
            replace = previous == draft_bytes(previous.rpartition(DRAFT_MARK)[0])
        data = draft_bytes(data)
    tmp = tempfile.NamedTemporaryFile(dir=output.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
        if replace:
            os.replace(tmp.name, output)
            return output
        # Atomic create-if-absent: an existence check followed by rename races.
        candidate, number = output, 1
        while True:
            try:
                os.link(tmp.name, candidate)
                return candidate
            except FileExistsError:
                require(auto, f"{output}: already exists; confirm before --replace")
                number += 1
                candidate = output.with_name(f"{output.stem}-{number}{output.suffix}")
    finally:
        Path(tmp.name).unlink(missing_ok=True)


GUIDE = """
Use Python 3.9+ in a private OS temporary directory. No target code needed.
  check WORK
  build WORK --output WORK/draft.html      (only unedited draft.html rebuilds in place)
  publish WORK/draft.html --output docs/walkthrough/NAME.html
Run publish from the repository root after both passes. Parent must exist.
Use --external only for a user-chosen destination outside this tree.
Add --auto for automatic names only, --replace for confirmed replacement only.
Publish copies bytes; you, not this tool, establish approval and provenance.

WORK/lesson.html • trusted, well-formed XML fragment using HTML and inline SVG.
Quote attributes; escape & and <; close tags. Top-level sections need id and
plain h2. No fixed order. Use #id links and pinned https links.
Roles: img, group, note, region, presentation, list, listitem. Use lowercase
IDs matching [a-z][a-z0-9-]*, unique across records and elements; wt- reserved.
A slot inserts a block once (values are reusable inline text). Example:

<section id="rule"><h2>When is the box empty?</h2>
  <p>Start with <slot ref="count"/> items.</p>
  <figure class="workspace">
    <div class="flow"><button id="test" data-lines="check:4-4">Compare</button></div>
    <slot ref="check"/><slot ref="run"/>
    <figcaption>Zero items make the comparison true.</figcaption>
  </figure>
  <slot ref="predict"/>
</section>

WORK/records.json • UTF-8. Example excerpt (add 4–9 more distinct questions
and their slots, near the material they test, before running check):
{
  "title":"An empty box",
  "values":{"count":"0"},
  "sources":{"check":{"path":"box.py","revision":"working copy","redacted":false,
    "start":4,"end":4,"text":"return count == 0"}},
  "traces":{"run":{"kind":"reconstruction","steps":[{"nodes":["test"],
    "operation":"Compare count to zero","input":{"value":"count"},
    "before":"count = 0","after":"count = 0","output":"True"}]}},
  "quizzes":{"predict":{"prompt":"What happens with a count of −1?","options":[
    {"label":"Empty","correct":false,"feedback":"It tests equality, not a lower bound.","link":"rule"},
    {"label":"Not empty","correct":true,"feedback":"Only zero matches.","link":"rule"}]}}
}

Required: title and quizzes. Each question needs ≥2 options, one true,
distinct labels, feedback and section IDs (without #). Review is automatic.
Sources: verbatim text with inclusive positive line numbers (LF separates
lines), relative path, revision or explicit absence, redacted boolean. Label
omissions in prose. Lexical coloring is approximate, not a language parser.
Diagram buttons take data-lines="source:first-last" or "source:line".
A trace has ≥1 step. nodes lists button IDs and supplies step source links.
kind: recorded run | reconstruction | bounded simulation. Describe limits.
Optional terms: "terms":{"head":{"label":"Head","definition":"Oldest item"}}.
Insert <slot ref="head"/> or <slot ref="head.definition"/> in prose or SVG.
Trace fields, question prompts, labels, feedback and comparison cells take
text, {"value":"id"} or a list combining them, e.g. ["Count: ",{"value":"count"}].
Reference values or terms by ID. Example comparison:
  "comparisons":{"effect":{"rows":[{"label":"Count","before":"1","after":{"value":"count"}}]}}
Optional columns: ["Request","v1","v2"] beside rows.

For an illustrated lead, use class="opening" on the first section. Its h2
becomes compact context (symbol, snapshot); follow with a short example and
a figure designed around the key relationship. At phone size, can you see
the outcome without hunting or panning? At desktop size, does the information
fill the space? Check the actual image, not just the bounding box. Reserve
.workspace for the linked inspection surface. Use .flow with .edge
spans between buttons for responsive directional connectors.
Author-native details/summary, figures and SVG can stand alone. Use .wide,
.scroll (with tabindex="0"), .flow, .workspace (two columns), .decision, .ok,
.error and .data. Give shapes text equivalents. See allowed TAGS and ATTRS
in this script. Never interpolate repository values into markup or scripts.

For a bespoke experiment add a slot and e.g.
"demos":{"box":{"title":"Try a count","values":["count"]}}.
Read only the listed facts via JSON.parse(document.body.dataset.values).
Use textContent for display.
Provide matching WORK/box.html (body fragment) and WORK/box.js (classic script)
written by the lesson author only. These run in an isolated iframe sandbox,
not in the article. Use no network, parent access or inline event attributes.
Use the shared custom properties in assets/theme.css for SVG and frame
styles, e.g. stroke="var(--active)" or color:var(--data). Reserve --edge
for decoration, --stroke for meaningful lines. Frame fonts use system
fallbacks rather than duplicating the files. The frame fits up to 4096px
with JS, defaults to 520px without it. Keep a static initial diagram visible
and describe it outside. Validation is not HTML sanitization.
"""


class Arguments(argparse.Namespace):
    # argparse populates the fields for the selected subcommand.
    command: str
    workspace: Path
    draft: Path
    output: Path
    external: bool
    auto: bool
    replace: bool


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, epilog=GUIDE + "\nTags: " + " ".join(sorted(TAGS)) +
                                     "\nAttributes (plus href, role, data-lines, ref): " +
                                     " ".join(sorted(ATTRS)),
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "build"):
        cmd = commands.add_parser(name, epilog="See assemble.py --help for the record format.")
        cmd.add_argument("workspace", type=Path)
        if name == "build":
            cmd.add_argument("--output", type=Path, required=True)
            cmd.add_argument("--replace", action="store_true",
                             help="confirm replacing other HTML, never lesson inputs")
    publish = commands.add_parser("publish", help="copy reviewed HTML unchanged")
    publish.add_argument("draft", type=Path)
    publish.add_argument("--output", required=True, type=Path)
    publish.add_argument("--external", action="store_true",
                         help="allow a user-chosen path outside the working directory")
    mode = publish.add_mutually_exclusive_group()
    mode.add_argument("--auto", action="store_true", help="suffix automatic name collisions")
    mode.add_argument("--replace", action="store_true", help="replace a confirmed destination")
    args = parser.parse_args(namespace=Arguments())
    try:
        if args.command == "publish":
            require(args.draft.is_file() and not args.draft.is_symlink()
                    and args.draft.suffix.lower() == ".html", "expected regular .html draft")
            if not args.external:
                inside_repository(args.output)
            if args.replace and args.output.exists():
                # Protect draft and inputs without reopening the lesson at publication.
                require(not args.output.parent.samefile(args.draft.parent)
                        and args.output.stat().st_nlink == 1,
                        "publish cannot replace files beside the draft or hard links")
            result = save(args.output, args.draft.read_bytes(), args.replace, args.auto)
            print(result.resolve())
            return
        lesson = Lesson(args.workspace)
        data = lesson.assemble().encode("utf-8")
        if args.command == "check":
            print("Checked", args.workspace.resolve())
        if args.command == "build":
            inputs = {"lesson.html", "records.json"}
            for key in lesson.groups["demos"]:
                inputs.update((key + ".html", key + ".js"))
            require(args.output.parent.samefile(args.workspace)
                    and args.output.name.lower() not in inputs
                    and not (args.output.exists() and any(
                        args.output.samefile(args.workspace / name) for name in inputs)),
                    "build beside lesson.html, never over a lesson input")
            print(save(args.output, data, replace=args.replace, draft=True).resolve())
    except RecursionError:
        parser.error("lesson.html or records.json: excessive nesting")
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
