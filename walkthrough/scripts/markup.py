"""Parse lesson.html and validate its structure and links against the records."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from pathlib import Path

from records import LineRange, Records, line_range, read, register, require, string

# Catch author errors, not a sanitizer. Target data never enters this parser.
TAGS = {
    "section",
    "h2",
    "h3",
    "h4",
    "p",
    "b",
    "i",
    "strong",
    "em",
    "span",
    "div",
    "a",
    "ul",
    "ol",
    "li",
    "code",
    "pre",
    "samp",
    "kbd",
    "small",
    "sup",
    "sub",
    "mark",
    "blockquote",
    "dl",
    "dt",
    "dd",
    "aside",
    "figure",
    "figcaption",
    "details",
    "summary",
    "table",
    "caption",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "br",
    "hr",
    "svg",
    "g",
    "path",
    "rect",
    "ellipse",
    "circle",
    "line",
    "polygon",
    "polyline",
    "text",
    "tspan",
    "title",
    "desc",
    "defs",
    "marker",
    "button",
    "slot",
}
ATTRS = {
    "id",
    "class",
    "title",
    "lang",
    "dir",
    "aria-label",
    "aria-hidden",
    "tabindex",
    "scope",
    "colspan",
    "rowspan",
    "viewBox",
    "width",
    "height",
    "fill",
    "stroke",
    "stroke-width",
    "stroke-dasharray",
    "stroke-linecap",
    "stroke-linejoin",
    "d",
    "points",
    "x",
    "y",
    "rx",
    "ry",
    "x1",
    "x2",
    "y1",
    "y2",
    "r",
    "cx",
    "cy",
    "transform",
    "text-anchor",
    "dominant-baseline",
    "marker-end",
    "marker-start",
    "markerWidth",
    "markerHeight",
    "refX",
    "refY",
    "orient",
}


ROLES: tuple[str, ...] = (
    "img",
    "group",
    "note",
    "region",
    "presentation",
    "list",
    "listitem",
)
TABLE_CHILDREN = {
    "table": {"caption", "thead", "tbody", "tr"},
    "thead": {"tr"},
    "tbody": {"tr"},
    "tr": {"td", "th"},
}
TABLE_PARTS: set[str] = set.union(*TABLE_CHILDREN.values())


def _check_tree(
    parent: ET.Element[str], block_slots: set[str], ancestors: tuple[str, ...] = ()
) -> None:
    # Reject shapes the HTML parser would discard or reparent.
    for node in parent:
        tag = node.tag
        where = f"lesson.html: invalid nesting of <{tag}> in <{parent.tag}>"
        if tag in TABLE_PARTS or parent.tag in TABLE_CHILDREN:
            require(tag in TABLE_CHILDREN.get(parent.tag, ()), where)
        if tag in ("a", "button"):
            require(not {"a", "button"}.intersection(ancestors), where)
        if "p" in ancestors:
            require(
                tag
                not in {
                    "p",
                    "section",
                    "h2",
                    "h3",
                    "h4",
                    "div",
                    "ul",
                    "ol",
                    "li",
                    "pre",
                    "blockquote",
                    "dl",
                    "dt",
                    "dd",
                    "aside",
                    "figure",
                    "figcaption",
                    "details",
                    "table",
                    "hr",
                },
                where,
            )
        if tag == "slot" and node.get("ref", "") in block_slots:
            require(
                not any(
                    ancestor in ancestors for ancestor in ("p", "svg", "button", "a")
                ),
                f"{where}: block slot needs a block container outside paragraphs, links, buttons and SVG",
            )
        _check_tree(node, block_slots, ancestors + (tag,))


def parse_fragment(workspace: Path) -> ET.Element[str]:
    fragment = read(workspace / "lesson.html")
    require(
        not re.search(r"@@\w+@@", fragment), "lesson.html: unresolved template token"
    )
    try:
        return ET.fromstring("<article>" + fragment + "</article>")
    except ET.ParseError as exc:
        raise ValueError(f"lesson.html (XML fragment): {exc}") from exc


class Markup:
    """Resolve element IDs and diagram ranges before rendering any slots."""

    def __init__(self, root: ET.Element[str], records: Records) -> None:
        self.root: ET.Element[str] = root
        self.ids: dict[str, str] = records.kinds.copy()
        self.lines: dict[str, LineRange] = {}
        self._unresolved_step_links: set[str] = set()
        self._records = records
        for node in self.root.iter():
            if "id" in node.attrib:
                register(self.ids, node.attrib["id"], node.tag)
        require(self.root.findall("section"), "lesson.html: need a top-level section")
        for section in self.root.findall("section"):
            key = section.get("id")
            heading = section.find("h2")
            if not key or heading is None or len(heading):
                raise ValueError("section: supply id and plain h2")
            string(heading.text, key + ".h2")
        _check_tree(self.root, records.kinds.keys() - records.facts.text.keys())
        svg_nodes = {node for svg in self.root.iter("svg") for node in svg.iter()}
        for node in list(self.root.iter())[1:]:
            self._validate_tag(node, node in svg_nodes)

    def _validate_tag(self, node: ET.Element[str], in_svg: bool) -> None:
        tag = node.tag
        where = f"lesson.html <{tag}>"
        require(tag in TAGS, f"{where}: unsupported element")
        for name, value in node.items():
            if name == "href" and tag == "a":
                if value.startswith("#wt-step-"):
                    # Verify against emitted cards, which need not precede their links.
                    self._unresolved_step_links.add(value)
                elif value.startswith("#"):
                    require(
                        value in ("#wt-start", "#wt-review")
                        or (
                            value[1:] in self.ids
                            and self.ids[value[1:]] not in ("values", "terms")
                        ),
                        f"{where} href: unknown target {value}",
                    )
                else:
                    require(
                        re.fullmatch(r"https://[A-Za-z0-9.-]+(?:/[^\s\\]*)?", value),
                        f"{where}: expected #id or https href",
                    )
            elif name == "role":
                require(value in ROLES, f"{where}: invalid role {value}")
            elif name == "font-size":
                require(
                    in_svg
                    and re.fullmatch(
                        r"(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:px|em|rem|%)?",
                        value.strip(),
                    ),
                    f"{where} font-size: expected a nonnegative SVG size",
                )
            elif tag == "section" and name == "data-short" and node in self.root:
                string(value, f"{where} data-short")
            elif (tag, name) in (("slot", "ref"), ("button", "data-lines")):
                continue
            else:
                require(name in ATTRS, f"{where}: unsupported attribute {name}")
                if "url(" in value.lower():
                    match = re.fullmatch(r"url\(#([a-z0-9-]+)\)", value)
                    require(
                        match and self.ids.get(match[1]) == "marker",
                        f"{where}: invalid local marker {value}",
                    )
        if tag in ("slot", "br", "hr"):
            require(not len(node) and not node.text, f"{where}: must be empty")
        if tag == "slot":
            require(set(node.keys()) == {"ref"}, f"{where}: expected ref only")
        if tag == "button":
            require(not in_svg, f"{where}: diagram stages must be outside SVG")
            key = node.get("id")
            spec = node.get("data-lines", "")
            span = line_range(spec)
            if not key or span is None:
                raise ValueError(
                    f"{where}: need id and data-lines=source:first-last, got {spec}"
                )
            src, lo, hi = span
            source = self._records.sources.get(src)
            require(
                source is not None and source["start"] <= lo <= hi <= source["end"],
                f"{where}: invalid range {spec}",
            )
            self.lines[key] = span

    def register_step(self, trace_id: str, number: int) -> str:
        step_id = f"wt-step-{trace_id}-{number}"
        self._unresolved_step_links.discard(f"#{step_id}")
        return step_id

    def check_step_links(self) -> None:
        if self._unresolved_step_links:
            target = min(self._unresolved_step_links)
            raise ValueError(f"lesson.html <a> href: unknown target {target}")

    def check_workspaces(self) -> None:
        traces = self._records.groups["traces"]
        if len(traces) > 1:
            # Independent cursors must not fight over the same source pane.
            workspaces = [
                parent
                for parent in self.root.iter()
                if "workspace" in parent.get("class", "").split()
                and any(
                    slot.get("ref", "") in traces for slot in parent.findall("slot")
                )
            ]
            require(
                len(workspaces) == len(traces),
                "lesson.html: put each trace directly in a separate .workspace",
            )
