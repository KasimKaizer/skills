#!/usr/bin/env python3
"""Build one portable walkthrough from an authored fragment and inert records."""
import argparse
import base64
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local(path):
    require(path.is_file() and not path.is_symlink(), f"{path}: need a local file")
    return path


def read(path):
    return string(local(path).read_text(encoding="utf-8"), str(path))


def script_hash(script):
    digest = hashlib.sha256(script.encode()).digest()
    return "'sha256-" + base64.b64encode(digest).decode() + "'"


def assets():
    styles, licenses = [], []
    for name, family in (("inter", "Inter"), ("jetbrains-mono", "JetBrains")):
        file = ASSETS / (name + ".woff2")
        font = local(file).read_bytes()
        require(font.startswith(b"wOF2"), f"{file}: expected WOFF2")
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


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"records.json: duplicate {key}")
        result[key] = value
    return result


def string(value, where):
    require(isinstance(value, str) and value.strip() and "\0" not in value,
            f"{where}: expected nonempty text without NUL")
    value.encode("utf-8")
    return value


def fields(obj, where, required, optional=""):
    require(isinstance(obj, dict), f"{where}: expected object")
    for name in required.split():
        require(name in obj, f"{where}: missing {name}")
    for name in obj:
        require(name in required.split() + optional.split(), f"{where}: unexpected {name}")


# Catch author errors, not a sanitizer. Target data never enters this parser.
TAGS = set("""section h2 h3 h4 p b i strong em span div a ul ol li code pre samp kbd
small sup sub mark blockquote dl dt dd aside figure figcaption details summary
table caption thead tbody tr th td br hr svg g path rect ellipse circle line
polygon polyline text tspan title desc defs marker button slot""".split())
ATTRS = set("""id class title lang dir aria-label aria-hidden tabindex scope colspan rowspan
viewBox width height fill stroke stroke-width stroke-dasharray stroke-linecap
stroke-linejoin d points x y rx ry x1 x2 y1 y2 r cx cy transform text-anchor
dominant-baseline marker-end marker-start markerWidth markerHeight refX refY orient""".split())


def link(target, label):
    return f'<a href="#{target}">{escape(label)}</a>'


# Lightweight lexical cues, not language parsing. Never normalize source tokens.
TOKEN = re.compile(r"""(?P<comment>\#.*|//.*)|(?P<literal>"[^"]*"|'[^']*'|\b\d+\b)"""
                   r"|(?P<keyword>\b(?:def|if|return|else|for|while|in|break|continue|"
                   r"from|import|try|except|raise|function|const|let|var|class|async|await|"
                   r"func|fn|pub|type|struct|SELECT|FROM|WHERE|JOIN|ON)\b)")


def highlight(line):
    result, start = [], 0
    for match in TOKEN.finditer(line):
        result.append(escape(line[start:match.start()]))
        result.append(f'<span class="{match.lastgroup}">{escape(match[0])}</span>')
        start = match.end()
    result.append(escape(line[start:]))
    return "".join(result).replace("\r", "&#13;")


class Lesson:
    def __init__(self, workspace):
        fragment = read(workspace / "lesson.html")
        require("@@" not in fragment, "lesson.html: unresolved template token")
        try:
            self.root = ET.fromstring("<article>" + fragment + "</article>")
        except ET.ParseError as exc:
            raise ValueError(f"lesson.html (XML fragment): {exc}") from exc
        self.data = json.loads(read(workspace / "records.json"), object_pairs_hook=unique)
        self.workspace = workspace
        self.demo_hashes = []
        kinds = "values quizzes sources traces comparisons demos"
        fields(self.data, "records.json", "title quizzes", kinds)
        string(self.data["title"], "title")
        self.index, self.used = [], set()
        self.ids, self.kinds = {}, {}
        for kind in kinds.split():
            group = self.data.get(kind, {})
            require(isinstance(group, dict), f"{kind}: expected object")
            if kind == "quizzes":
                require(5 <= len(group) <= 10, "quizzes: supply 5–10 questions")
            for key in group:
                self.register(key, kind)
                self.kinds[key] = kind
        self.lines = {}
        for key, source in self.data.get("sources", {}).items():
            fields(source, key, "path start end revision redacted text")
            path = string(source["path"], key + ".path")
            require(not any(part in ("", ".", "..") for part in path.split("/"))
                    and "\\" not in path and not re.match("[a-zA-Z]:", path),
                    f"{key}.path: expected repository-relative path")
            string(source["revision"], key + ".revision")
            require(type(source["redacted"]) is bool, f"{key}.redacted: expected boolean")
            text = string(source["text"], key + ".text")
            start, end = source["start"], source["end"]
            require(type(start) is type(end) is int and 0 < start <= end
                    and end - start == text.removesuffix("\n").count("\n"),
                    f"{key}: start/end must match excerpt lines")
        for node in self.root.iter():
            if "id" in node.attrib:
                self.register(node.get("id"), node.tag)
        require(self.root.findall("section"), "lesson.html: need a top-level section")
        for section in self.root.findall("section"):
            heading = section.find("h2")
            require(section.get("id") and heading is not None and not len(heading),
                    "section: supply id and plain h2")
            string(heading.text, section.get("id") + ".h2")
        for node in list(self.root.iter())[1:]:
            self.validate_tag(node)

    def register(self, key, kind):
        require(re.fullmatch("[a-z][a-z0-9-]*", key) and not key.startswith("wt-"),
                f"{kind}: invalid or reserved ID {key}")
        require(key not in self.ids, f"{kind}: duplicate ID {key}")
        self.ids[key] = kind

    def validate_tag(self, node):
        tag = node.tag
        where = f"lesson.html <{tag}>"
        require(tag in TAGS, f"{where}: unsupported element")
        for name, value in node.items():
            if name == "href" and tag == "a":
                if value.startswith("#"):
                    require(value[1:] in self.ids and self.ids[value[1:]] != "values",
                            f"{where} href: unknown target {value}")
                else:
                    require(re.fullmatch(r"https://[A-Za-z0-9.-]+/[^\s\\]*", value),
                            f"{where}: expected #id or https href")
            elif name == "role":
                require(value in ("img", "group", "note", "region", "presentation", "list", "listitem"),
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
            require(key and match, f"{where}: need id and data-lines=source:first-last, got {spec}")
            source = self.data.get("sources", {}).get(match[1])
            lo, hi = int(match[2]), int(match[3] or match[2])
            require(source and source["start"] <= lo <= hi <= source["end"],
                    f"{where}: invalid range {spec}")
            self.lines[key] = (match[1], lo, hi)

    def value(self, item, where):
        if isinstance(item, dict):
            fields(item, where, "value")
            key = string(item["value"], where)
            require(self.kinds.get(key) == "values", f"{where}: unknown value {key}")
            return self.slot(key)
        return escape(string(item, where))

    def source(self, key, source):
        first = source["start"]
        name = f'{escape(source["path"])}:{first}–{source["end"]}'
        status = " · redacted" if source["redacted"] else ""
        rows = []
        lines = source["text"].removesuffix("\n").split("\n")
        for number, line in enumerate(lines, first):
            targets = [node for node, (src, lo, hi) in self.lines.items()
                       if src == key and lo <= number <= hi]
            refs = " ".join(targets)
            rows.append(f'<span class="line" data-number="{number}" data-nodes="{refs}">'
                        f'{highlight(line)}</span>')
        code = "\n".join(rows) + ("\n" if source["text"].endswith("\n") else "")
        return (f'<div id="{key}" class="source"><div>{name} · '
                f'{escape(source["revision"])}{status}</div>'
                f'<pre tabindex="0"><code>{code}</code></pre></div>')

    def trace(self, key, trace):
        fields(trace, key, "kind steps")
        steps, kind = trace["steps"], trace["kind"]
        require(kind in ("recorded run", "reconstruction", "bounded simulation"),
                f"{key}: unknown trace kind")
        require(isinstance(steps, list) and steps, f"{key}: need at least one step")
        cards = []
        operations = []
        for i, step in enumerate(steps):
            where = f"{key}.steps[{i}]"
            fields(step, where, "nodes operation input before after output")
            operations.append(self.value(step["operation"], where + ".operation"))
        operations.append("Done")
        for i, step in enumerate(steps):
            where = f"{key}.steps[{i}]"
            nodes = step["nodes"]
            require(isinstance(nodes, list) and nodes, f"{where}: need diagram nodes")
            sources = []
            for node in nodes:
                require(string(node, where) in self.lines, f"{where}: unknown node {node}")
                src, lo, hi = self.lines[node]
                suffix = str(lo) if lo == hi else f"{lo}–{hi}"
                sources.append(link(src, f'{self.data["sources"][src]["path"]}:{suffix}'))
            terms = "".join(f'<div><dt>{field.title()}</dt><dd>'
                            f'{self.value(step[field], where+"."+field)}</dd></div>'
                            for field in ("input", "before", "after", "output"))
            op = operations[i]
            terms += f"<div><dt>Next operation</dt><dd>{operations[i+1]}</dd></div>"
            cards.append(f'<div class="step" data-nodes="{" ".join(nodes)}">'
                         f'<strong>{i+1}/{len(steps)} · {op}</strong><dl>{terms}</dl>'
                         + " · ".join(sources) + '</div>')
        return (f'<div class="trace" id="{key}"><div class="kind">{kind}</div>'
                '<div class="controls" hidden><button>Previous</button><button>Next</button>'
                '<button>Reset</button></div><div aria-live="polite">'
                + "".join(cards) + '</div></div>')

    def quiz(self, key, quiz):
        fields(quiz, key, "prompt options")
        string(quiz["prompt"], key + ".prompt")
        choices = quiz["options"]
        require(isinstance(choices, list) and len(choices) >= 2, f"{key}: need multiple options")
        for i, option in enumerate(choices):
            where = f"{key}.options[{i}]"
            fields(option, where, "label feedback link correct")
            for name in ("label", "feedback", "link"):
                string(option[name], where + "." + name)
            require(type(option["correct"]) is bool, f"{where}.correct: expected boolean")
            require(self.ids.get(option["link"]) == "section", f"{where}.link: need a section")
        require(sum(o["correct"] for o in choices) == 1, f"{key}: need one correct option")
        require(len({o["label"].strip() for o in choices}) == len(choices), f"{key}: duplicate labels")
        number = len(self.index) + 1
        self.index.append(f'<li>{link(key, quiz["prompt"])}</li>')
        options = []
        for item in quiz["options"]:
            answer, tone = ("Correct", "ok") if item["correct"] else ("Try again", "error")
            options.append(
                f'<div><button>{escape(item["label"])}</button>'
                f'<p><strong class="{tone}">{answer}.</strong> {escape(item["feedback"])} '
                f'{link(item["link"], "Explanation")}</p></div>')
        return (f'<fieldset class="quiz" id="{key}"><legend><span>Practice {number:02d}</span>{escape(quiz["prompt"])}</legend>'
                + "".join(options) + '</fieldset>')

    def comparison(self, key, comparison):
        fields(comparison, key, "rows", "columns")
        columns = comparison.get("columns", ["Item", "Before", "After"])
        require(isinstance(columns, list) and len(columns) == 3, f"{key}.columns: need 3 labels")
        headers = "".join(f'<th scope="col">{escape(string(col, key+".columns"))}</th>'
                          for col in columns)
        rows = comparison["rows"]
        require(isinstance(rows, list) and rows, f"{key}: expected comparison rows")
        body = []
        for i, row in enumerate(rows):
            where = f"{key}.rows[{i}]"
            fields(row, where, "label before after")
            label, before, after = (self.value(row[name], where + "." + name)
                                    for name in ("label", "before", "after"))
            change = '<span class="changed" aria-label="Different from previous column"></span>' if before != after else ""
            body.append(f'<tr><th scope="row">{label}</th><td>{before}</td>'
                        f'<td>{after}{change}</td></tr>')
        return (f'<table id="{key}" class="compare"><thead><tr>{headers}'
                '</tr></thead><tbody>' + "".join(body) + '</tbody></table>')

    def demo(self, key, demo):
        fields(demo, key, "title")
        title = escape(string(demo["title"], key + ".title"))
        fragment = read(self.workspace / (key + ".html"))
        script = read(self.workspace / (key + ".js"))
        require(not re.search(r"</script", script, re.I), f"{key}.js: unsafe script end")
        script = """(() => {
  const measure = () => parent.postMessage({
    walkthroughHeight: Math.ceil(document.body.getBoundingClientRect().height)
  }, "*");
  new ResizeObserver(measure).observe(document.body);
  addEventListener("message", event => {
    if (event.source === parent && event.data === "measure") measure();
  });
})();
""" + script
        self.demo_hashes.append(script_hash(script))
        document = (f'<!doctype html><meta charset="utf-8"><style>{read(ASSETS / "theme.css")}'
                    'body{margin:0;display:flow-root;color:var(--ink);font:16px system-ui}</style>'
                    f'<body>{fragment}<script>{script}</script>')
        return (f'<iframe id="{key}" title="{title}" sandbox="allow-scripts" '
                f'srcdoc="{escape(document)}"></iframe>')

    def slot(self, key):
        require(key in self.kinds, f"slot: unknown record {key}")
        kind = self.kinds[key]
        require(kind == "values" or key not in self.used, f"slot: duplicate {key}")
        self.used.add(key)
        if kind == "values":
            return escape(string(self.data[kind][key], key))
        record = self.data[kind][key]
        render = {"sources": self.source, "traces": self.trace, "quizzes": self.quiz,
                  "comparisons": self.comparison, "demos": self.demo}
        return render[kind](key, record)

    def render(self, node):
        if node.tag == "slot":
            return self.slot(node.get("ref"))
        attrs = "".join(f' {name}="{escape(value)}"' for name, value in node.items())
        children = "".join(self.render(child) + escape(child.tail or "") for child in node)
        return f'<{node.tag}{attrs}>{escape(node.text or "")}{children}</{node.tag}>'

    def assemble(self):
        lesson = self.render(self.root)
        for key in self.kinds:
            require(key in self.used, f"{key}: missing slot")
        contents = [link(s.get("id"), s.findtext("h2")) for s in self.root.findall("section")]
        contents.append(link("wt-review", "Review"))
        fields = dict(title=escape(self.data["title"]), lesson=lesson,
                      contents=" ".join(contents), index="".join(self.index))
        fields.update(assets())
        if self.demo_hashes:
            fields["policy"] += " " + " ".join(self.demo_hashes) + "; frame-src 'self'"
        template = read(ASSETS / "template.html")
        tokens = re.findall(r"@@(\w+)@@", template)
        for token in tokens:
            require(token in fields, f"template.html: unknown slot {token}")
        for token in fields:
            require(tokens.count(token) == (2 if token == "title" else 1),
                    f"template.html: missing or duplicate {token}")
        require("@@" not in re.sub(r"@@\w+@@", "", template), "template.html: malformed slot")
        return re.sub(r"@@(\w+)@@", lambda m: fields[m[1]], template)


def destination(output):
    require(output.suffix.lower() == ".html" and not output.is_symlink()
            and (not output.exists() or output.is_file()),
            f"{output}: expected regular .html output")
    require(output.parent.is_dir() and not output.parent.is_symlink(),
            f"{output}: use an existing real parent directory")


def save(output, data, replace=True, auto=False):
    destination(output)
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
  build WORK --output WORK/draft.html      (replaces draft atomically)
  publish WORK/draft.html --output PATH    (after both passes, parent exists)
Add --auto for automatic names only, --replace for confirmed replacement only.
Publish copies bytes; you, not this tool, establish approval and provenance.

WORK/lesson.html • trusted, well-formed XML fragment using HTML and inline SVG.
Quote attributes; escape & and <; close tags. Top-level sections need id and
plain h2. No fixed order. Use #id links and pinned https links. Use lowercase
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
Each operation, input, before, after and output accepts text or {"value":"id"}.
Use the same two forms for label/before/after in comparison rows:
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

For a bespoke experiment supply a slot and e.g. "demos":{"box":{"title":"Try a count"}}.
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


def main():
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
    publish = commands.add_parser("publish", help="copy reviewed HTML unchanged")
    publish.add_argument("draft", type=Path)
    publish.add_argument("--output", required=True, type=Path)
    mode = publish.add_mutually_exclusive_group()
    mode.add_argument("--auto", action="store_true", help="suffix automatic name collisions")
    mode.add_argument("--replace", action="store_true", help="replace a confirmed destination")
    args = parser.parse_args()
    try:
        if args.command == "publish":
            require(args.draft.is_file() and not args.draft.is_symlink()
                    and args.draft.suffix == ".html", "expected regular .html draft")
            result = save(args.output, args.draft.read_bytes(), args.replace, args.auto)
            print(result.resolve())
            return
        lesson = Lesson(args.workspace)
        data = lesson.assemble().encode("utf-8")
        if args.command == "check":
            print("Checked", args.workspace.resolve())
        if args.command == "build":
            inputs = {"lesson.html"} | {key + ".html" for key in lesson.data.get("demos", {})}
            require(args.output.parent.resolve() == args.workspace.resolve()
                    and args.output.name.lower() not in inputs,
                    "build a draft beside lesson.html, not over it")
            print(save(args.output, data).resolve())
    except RecursionError:
        parser.error("lesson.html or records.json: excessive nesting")
    except (ValueError, OSError, ET.ParseError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
