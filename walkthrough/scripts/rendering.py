"""Render validated lesson markup and records as one standalone HTML document."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

from assets import PageAssets
from markup import Markup, parse_fragment
from records import (
    LineRange,
    Records,
    execution_ranges,
    fields,
    record_array,
    require,
    string,
)


def assemble(workspace: Path) -> tuple[bytes, set[str]]:
    """Return the HTML and the input names a draft must not overwrite."""
    root = parse_fragment(workspace)
    records = Records(workspace)
    markup = Markup(root, records)
    document = _Renderer(records, markup, PageAssets(workspace)).document()
    return document.encode("utf-8"), records.input_names()


def link(target: str, label: str) -> str:
    return f'<a href="#{target}">{escape(label)}</a>'


# Lightweight lexical cues, not language parsing. Never normalize source tokens.
TOKEN: re.Pattern[str] = re.compile(
    r"""(?P<comment>\#.*|//.*)|(?P<literal>"[^"]*"|'[^']*'|\b\d+\b)"""
    r"|(?P<keyword>\b(?:def|if|return|else|for|while|in|break|continue|"
    r"from|import|try|except|raise|function|const|let|var|class|async|await|"
    r"func|fn|pub|type|struct|SELECT|FROM|WHERE|JOIN|ON)\b)"
)


def highlight(line: str) -> str:
    result: list[str] = []
    start = 0
    for match in TOKEN.finditer(line):
        result.append(escape(line[start : match.start()]))
        result.append(f'<span class="{match.lastgroup}">{escape(match[0])}</span>')
        start = match.end()
    result.append(escape(line[start:]))
    return "".join(result).replace("\r", "&#13;")


def line_id(source: str, number: int) -> str:
    return f"wt-line-{source}-{number}"


class _Renderer:
    def __init__(self, records: Records, markup: Markup, assets: PageAssets) -> None:
        self.records = records
        self.facts = records.facts
        self.markup = markup
        self.assets = assets
        self.index: list[str] = []

    def document(self) -> str:
        lesson = self.render(self.markup.root)
        self.markup.check_step_links()
        self.records.check_usage()
        self.markup.check_workspaces()
        contents = [
            link(s.attrib["id"], s.findtext("h2", ""))
            for s in self.markup.root.findall("section")
        ]
        contents.append(link("wt-review", "Review"))
        return self.assets.page(
            title=self.records.title,
            lesson=lesson,
            contents=" ".join(contents),
            index="".join(self.index),
        )

    def render(self, node: ET.Element[str]) -> str:
        if node.tag == "slot":
            return self.slot(node.attrib["ref"])
        attributes = node.attrib
        if node.tag == "pre":
            attributes = attributes.copy()
            attributes.setdefault("tabindex", "0")
            classes = attributes.get("class", "")
            if "scroll" not in classes.split():
                attributes["class"] = (classes + " scroll").strip()
        attrs = "".join(
            f' {name}="{escape(value)}"' for name, value in attributes.items()
        )
        if node.tag == "button":
            attrs += " disabled"
        if node.tag in ("br", "hr"):
            return f"<{node.tag}{attrs}>"
        children: list[str] = []
        for child in node:
            content = self.render(child)
            if (
                child.tag == "table"
                or child.get("ref", "") in self.records.groups["comparisons"]
            ) and ("scroll" not in node.get("class", "").split()):
                wide = " wide" if "wide" in child.get("class", "").split() else ""
                content = f'<div class="scroll{wide}" tabindex="0">{content}</div>'
            children.append(content + escape(child.tail or ""))
        return f"<{node.tag}{attrs}>{escape(node.text or '')}{''.join(children)}</{node.tag}>"

    def slot(self, key: str) -> str:
        if key in self.facts.text:
            return escape(self.facts.get(key, "slot"))
        kind, record = self.records.take_block(key)
        if kind == "sources":
            return self.source(key)
        render = {
            "traces": self.trace,
            "quizzes": self.quiz,
            "comparisons": self.comparison,
            "demos": self.demo,
        }
        return render[kind](key, record)

    def value(self, item: object, where: str) -> str:
        return escape(self.facts.resolve(item, where))

    def source(self, key: str) -> str:
        source = self.records.sources[key]
        first = source["start"]
        name = f"{escape(source['path'])}:{first}–{source['end']}"
        status = " · redacted" if source["redacted"] else ""
        rows = []
        lines = source["text"].removesuffix("\n").split("\n")
        for number, line in enumerate(lines, first):
            targets = [
                node
                for node, (src, lo, hi) in self.markup.lines.items()
                if src == key and lo <= number <= hi
            ]
            refs = " ".join(targets)
            rows.append(
                f'<span class="line" id="{line_id(key, number)}" data-number="{number}" data-nodes="{refs}">'
                f"{highlight(line)}</span>"
            )
        code = "\n".join(rows) + ("\n" if source["text"].endswith("\n") else "")
        return (
            f'<div id="{key}" class="source" data-source><div>{name} · '
            f"{escape(source['revision'])}{status}</div>"
            f'<pre tabindex="0"><code>{code}</code></pre></div>'
        )

    def line_link(self, span: LineRange) -> str:
        src, lo, hi = span
        suffix = str(lo) if lo == hi else f"{lo}–{hi}"
        return link(line_id(src, lo), f"{self.records.sources[src]['path']}:{suffix}")

    def trace(self, key: str, record: object) -> str:
        trace = fields(record, key, "kind steps")
        kind = trace["kind"]
        if not isinstance(kind, str) or kind not in (
            "recorded run",
            "reconstruction",
            "bounded simulation",
        ):
            raise ValueError(f"{key}: unknown trace kind")
        step_error = f"{key}: need at least one step"
        entries = record_array(trace["steps"], step_error)
        require(entries, step_error)
        cards: list[str] = []
        steps: list[dict[str, object]] = []
        operations: list[str] = []
        for i, entry in enumerate(entries):
            where = f"{key}.steps[{i}]"
            step = fields(
                entry, where, "nodes operation input before after output", "execute"
            )
            steps.append(step)
            operations.append(self.value(step["operation"], where + ".operation"))
        operations.append("Done")
        for i, step in enumerate(steps):
            where = f"{key}.steps[{i}]"
            node_error = f"{where}: need diagram nodes"
            nodes = record_array(step["nodes"], node_error)
            require(nodes, node_error)
            sources: dict[str, LineRange] = {}
            for raw_node in nodes:
                node = string(raw_node, where)
                require(node in self.markup.lines, f"{where}: unknown node {node}")
                require(node not in sources, f"{where}: duplicate node {node}")
                sources[node] = self.markup.lines[node]
            spans = list(sources.values())
            execute_attr = ""
            source_label = "Inspection context"
            if "execute" in step:
                spans = execution_ranges(step["execute"], spans, where + ".execute")
                source_label = "Reached lines"
                ids = dict.fromkeys(
                    line_id(src, n) for src, lo, hi in spans for n in range(lo, hi + 1)
                )
                execute_attr = f' data-execute="{" ".join(ids)}"'
            terms = "".join(
                f'<div data-field="{field}"><dt>{field.title()}</dt><dd>'
                f"{self.value(step[field], where + '.' + field)}</dd></div>"
                for field in ("output", "input", "before", "after")
            )
            op = operations[i]
            terms += f"<div><dt>Next operation</dt><dd>{operations[i + 1]}</dd></div>"
            step_id = self.markup.register_step(key, i + 1)
            cards.append(
                f'<div class="step" id="{step_id}" data-nodes="{" ".join(sources)}"{execute_attr}>'
                f"<strong>{i + 1}/{len(steps)} · {op}</strong><dl>{terms}</dl>{source_label}: "
                + " · ".join(self.line_link(span) for span in spans)
                + "</div>"
            )
        return (
            f'<div class="trace" data-trace id="{key}"><div class="kind">{kind}</div>'
            '<p class="trace-hint">Read the steps in order. Follow the links to the source.</p>'
            '<div class="controls" hidden><button>Previous</button><button>Next</button>'
            '<button>Reset</button></div><div aria-live="polite">'
            + "".join(cards)
            + "</div></div>"
        )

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
            require(
                self.markup.ids.get(section) == "section",
                f"{where}.link: need a section",
            )
            correct_count += correct
            answer, tone = ("Correct", "ok") if correct else ("Try again", "error")
            options.append(
                f"<div><details><summary>{label}</summary>"
                f'<p><strong class="{tone}">{answer}.</strong> {feedback} '
                f"{link(section, 'Explanation')}</p></details></div>"
            )
        require(correct_count == 1, f"{key}: need one correct option")
        self.index.append(f"<li>{link(key, prompt)}</li>")
        return (
            f'<fieldset class="quiz" data-quiz id="{key}"><legend><span>Practice {len(self.index):02d}</span>{escape(prompt)}</legend>'
            + "".join(options)
            + "</fieldset>"
        )

    def comparison(self, key: str, record: object) -> str:
        comparison = fields(record, key, "rows", "columns")
        columns_error = f"{key}.columns: need 3 labels"
        columns = record_array(
            comparison.get("columns", ["Item", "Before", "After"]), columns_error
        )
        require(len(columns) == 3, columns_error)
        headers = "".join(
            f'<th scope="col">{self.value(col, key + ".columns")}</th>'
            for col in columns
        )
        rows_error = f"{key}: expected comparison rows"
        rows = record_array(comparison["rows"], rows_error)
        require(rows, rows_error)
        body: list[str] = []
        for i, entry in enumerate(rows):
            where = f"{key}.rows[{i}]"
            row = fields(entry, where, "label before after")
            label, before, after = (
                self.value(row[name], where + "." + name)
                for name in ("label", "before", "after")
            )
            change = (
                '<span class="changed"> (different)</span>' if before != after else ""
            )
            body.append(
                f'<tr><th scope="row">{label}</th><td>{before}</td>'
                f"<td>{after}{change}</td></tr>"
            )
        return (
            f'<table id="{key}" class="compare"><thead><tr>{headers}'
            "</tr></thead><tbody>" + "".join(body) + "</tbody></table>"
        )

    def demo(self, key: str, record: object) -> str:
        demo = fields(record, key, "title", "values")
        title = self.value(demo["title"], key + ".title")
        where = key + ".values"
        references = record_array(
            demo.get("values", []), f"{where}: expected list of IDs"
        )
        names = (string(item, where) for item in references)
        bindings = {name: self.facts.get(name, where) for name in names}
        document = self.assets.demo_document(key, bindings)
        return (
            f'<iframe id="{key}" title="{title}" sandbox="allow-scripts" '
            f'srcdoc="{escape(document)}"></iframe>'
        )
