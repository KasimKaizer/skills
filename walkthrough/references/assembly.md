# Assembly and delivery

## Prepare the workspace

Use Python 3.9+. Keep the lesson, evidence, temporary assets and draft in the private workspace. Assembly uses the skill's scripts and assets, not the target project's toolchain.

In the commands below, set `$SKILL` to the absolute path of the Walkthrough skill directory and `$WORK` to the absolute path of the workspace.

## Author the lesson

Write the narrative and diagrams in `lesson.html`. Use `records.json` for shared terms and values, source excerpts, traces, questions, comparisons and demonstration definitions. Reference each fact by ID wherever views must agree. Consult the project's glossary when available.

Pass repository content only as inert data, encoded for its destination. Keep target text out of executable code and styles. Bind it through text and data fields, never as raw markup. Do not embed tracking or unexpected requests. Validation is not HTML sanitization.

Write `lesson.html` as a well-formed XML fragment using the [supported elements and attributes](#supported-markup). Quote attributes, escape `&` and `<`, and close every element.

Write `records.json` in UTF-8. Supply a nonblank `title`. Each record group is an object keyed by ID. `quizzes` must be nonempty. Use only the documented fields and unique JSON keys.

Record IDs and element IDs must be unique across both files and match `[a-z][a-z0-9-]*`. The `wt-` prefix is reserved.

Use `<slot ref="id"/>` to insert a record. Insert each source, trace, question, comparison and demonstration exactly once. Reference every shared value and term at least once.

### Worked example

This example connects a shared value, a source excerpt, a trace step and a reasoning question across both files.

**`lesson.html`**

```xml
<section id="rule" data-short="Empty box">
  <h2>When is the box empty?</h2>

  <p>
    Start with <slot ref="count"/> items.
    <a href="#wt-step-run-1">Read the comparison step.</a>
  </p>

  <figure class="workspace">
    <div class="flow">
      <button id="test" data-lines="check:4-4">Compare</button>
    </div>

    <slot ref="check"/>
    <slot ref="run"/>

    <figcaption>
      With a count of zero, the comparison returns True.
      This reconstruction shows the comparison, not how the count was obtained.
    </figcaption>
  </figure>

  <slot ref="predict"/>
</section>
```

**`records.json`**

```json
{
  "title": "An empty box",
  "values": {
    "count": "0"
  },
  "sources": {
    "check": {
      "path": "box.py",
      "revision": "working copy",
      "redacted": false,
      "start": 4,
      "end": 4,
      "text": "return count == 0"
    }
  },
  "traces": {
    "run": {
      "kind": "reconstruction",
      "steps": [
        {
          "nodes": ["test"],
          "execute": ["check:4"],
          "operation": "Compare count to zero",
          "input": {"value": "count"},
          "before": ["count = ", {"value": "count"}],
          "after": ["count = ", {"value": "count"}],
          "output": "True"
        }
      ]
    }
  },
  "quizzes": {
    "predict": {
      "prompt": "What happens with a count of −1?",
      "options": [
        {
          "label": "Empty",
          "correct": false,
          "feedback": "It tests equality, not a lower bound.",
          "link": "rule"
        },
        {
          "label": "Not empty",
          "correct": true,
          "feedback": "Only zero matches.",
          "link": "rule"
        }
      ]
    }
  }
}
```

### Markup and layout

Include at least one top-level section. Each needs an `id` and a direct `h2` containing plain, nonblank text. Use `data-short` for an optional compact section label.

Keep `slot`, `br` and `hr` empty. A slot accepts only `ref`. Place block slots for sources, traces, questions, comparisons and demonstrations outside paragraphs, links, buttons and SVG. Do not nest links or buttons inside one another.

Reuse the supplied presentation and interaction mechanisms. Use custom SVG and isolated, author-written demonstrations when the subject requires them.

| Class | Effect |
|---|---|
| `.opening` | Styles the first section as an illustrated introduction. Use its `h2` to introduce what the reader will learn, followed by a compact scope note naming the symbol and snapshot. |
| `.wide` | Lets content extend beyond the prose width. |
| `.scroll` | Keeps overflow inside a scrollable container. |
| `.flow` | Arranges connected stages responsively. |
| `.edge` | Adds a directional connector between stages in a flow. |
| `.workspace` | As a direct child of `section`, places linked source and trace content side by side, stacking them on narrow screens. |
| `.decision`, `.ok`, `.error`, `.data` | Apply the corresponding theme text colors. |

Tables, comparisons and `pre` blocks scroll locally when needed. For other wide content, use a container with `class="scroll"` and `tabindex="0"`.

SVG `font-size` accepts nonnegative numbers, optionally followed by `px`, `em`, `rem` or `%`. Use `url(#id)` only for a local marker.

Use the shared properties in [theme.css](../assets/theme.css) for SVG and demonstration styles. Set SVG `fill` or `stroke` using `currentColor` or a theme property such as `stroke="var(--active)"`. Reserve `--edge` for decoration and `--stroke` for meaningful lines.

### Links

Use `href` on `a` elements. Link to named elements and inserted blocks with `#id`. Values and terms are text bindings, not link targets.

| Target | Destination |
|---|---|
| `#wt-start` | Start of the walkthrough |
| `#wt-review` | Review questions |
| `#wt-step-TRACEID-N` | Step `N` of the named trace, without advancing execution |

Step numbers start at 1. Use pinned HTTPS links for external evidence.

### Shared values and terms

Store reusable text as nonblank strings in `values`. Define each term with a `label` and `definition`.

```json
"terms": {
  "head": {
    "label": "Head",
    "definition": "Oldest item"
  }
}
```

Insert `<slot ref="head"/>` for the label or `<slot ref="head.definition"/>` for the definition. Text slots work in prose and SVG and can be reused.

**Composed text** can be a string, a reference such as `{"value":"count"}`, or a list combining them:

```json
["Count: ", {"value": "count"}]
```

References resolve to shared values, term labels or definitions. List items join without separators. The result must be nonblank.

Use composed text in trace operations, inputs, before and after states, outputs, question prompts, option labels and feedback, comparison headings and cells, and demonstration titles.

### Source excerpts

| Field | Content |
|---|---|
| `path` | Repository-relative source path. |
| `revision` | Nonblank snapshot or revision identifier. Use `"unversioned"` when absent. |
| `start`, `end` | Inclusive, one-based line numbers matching the excerpt. |
| `text` | Verbatim source string with LF line breaks. Preserve whitespace; replace only private content. |
| `redacted` | Boolean indicating whether private content has already been replaced. |

`redacted: true` labels an already-redacted excerpt; it hides nothing. Identify omissions in the surrounding prose. Syntax coloring is approximate.

### Linked inspection and execution traces

#### Stages and source ranges

Every `button` in `lesson.html` represents a source-linked stage. Place it outside SVG. Give it an `id` and `data-lines="source:line"` or `data-lines="source:first-last"`. Use the excerpt's ID and original line numbers. The range defines what readers can inspect.

#### Trace steps

Set `kind` to `recorded run`, `reconstruction` or `bounded simulation`. Describe the trace's limits in adjacent prose. Supply one or more `steps` in execution order.

| Field | Content |
|---|---|
| `nodes` | An array of one or more distinct stage IDs. |
| `operation` | The operation performed in this step. |
| `input` | The input to that operation. |
| `before` | Relevant state immediately before the operation. |
| `after` | Relevant state immediately afterward. |
| `output` | The operation's result, such as a return value, decision or emitted event. |
| `execute` | Optional source ranges reached during the operation. |

The assembler displays the following step's `operation` as the next operation. Without JavaScript, all steps appear in order with their source links.

#### Reached statements

Omit `execute` to show the stages' source ranges as inspection context.

To highlight reached statements, supply `execute` as a nonempty list of distinct ranges using the `data-lines` syntax. Each range must fall within a listed stage's range. Include only statements the evidence shows this step reached. These ranges replace the step's ordinary source links.

```xml
<button id="choose" data-lines="branch:12-18">Choose a path</button>
```

```json
"nodes": ["choose"],
"execute": ["branch:12-13", "branch:18"]
```

Readers can inspect lines 12–18. The step highlights lines 12–13 and 18.

#### Workspaces

Reserve `.workspace` for linked inspection. Place one trace directly inside it beside its initial source. Multiple traces require separate workspaces. Other sources can appear elsewhere; the pane follows each step.

Within `.flow`, place `<span class="edge"></span>` between stage buttons for responsive directional connectors.

### Reasoning questions

Each question needs a `prompt` and at least two `options`. Each option requires:

- `label`: distinct answer text.
- `correct`: a boolean, with exactly one `true` per question.
- `feedback`: the explanation for that answer.
- `link`: the relevant section ID without `#`.

The assembler supplies feedback controls, retries, expandable answers without JavaScript and a “Review questions” list linking to the original questions in lesson order.

### Comparisons

Provide one or more `rows`, each with `label`, `before` and `after`. To replace the default headings, supply exactly three `columns` alongside `rows`.

```json
"comparisons": {
  "effect": {
    "columns": ["Request", "v1", "v2"],
    "rows": [
      {
        "label": "Count",
        "before": "1",
        "after": {"value": "count"}
      }
    ]
  }
}
```

The assembler marks rows whose before and after text differs.

### Custom demonstrations

```json
"demos": {
  "box": {
    "title": "Try a count",
    "values": ["count"]
  }
}
```

Choose a demonstration ID other than `lesson` or `draft` to avoid filename collisions. Provide `box.html` (a body fragment) and `box.js` (a classic script) beside `lesson.html`. Insert `<slot ref="box"/>`.

The optional `values` list exposes the named facts as strings through `JSON.parse(document.body.dataset.values)`. Display repository text with `textContent`.

Write the HTML and JavaScript yourself. The demonstration runs in a sandboxed iframe. Use no network requests, parent access or inline event handlers.

The frame uses system fonts and adjusts to its content up to 4096px with JavaScript. Without JavaScript, its height is 520px. Keep an initial diagram visible and explain it in the surrounding article.

## Validate and build

```bash
python3 -IB "$SKILL/scripts/assemble.py" check "$WORK"
python3 -IB "$SKILL/scripts/assemble.py" build "$WORK" \
  --output "$WORK/draft.html"
```

A passing check validates the inputs' structure, not the walkthrough's accuracy or completeness.

Correct errors in the inputs and rebuild. An unedited `draft.html` can be rebuilt in place. If you cannot assemble the draft, stop and report the blocker.

## Publish

Publish the exact draft that passed review. From the target repository root, create `docs/walkthrough/` if needed.

For an automatically chosen name, use a kebab-case subject, abbreviated commit, range or PR identifier for `NAME`.

```bash
python3 -IB "$SKILL/scripts/assemble.py" publish "$WORK/draft.html" \
  --output docs/walkthrough/NAME.html --auto
```

Use `--auto` only for automatically chosen names. Omit it for a user-specified destination. Use `--external` only for a user-chosen destination outside the working directory. Use `--replace` only with confirmed permission to replace an existing file. Without a writable repository, ask where to save.

`publish` prints the final absolute path.

Preserve the previous file on failure. Leave Git configuration, staging and commits untouched. Discard temporary inputs when finished. Retain an incomplete draft only at the reported temporary path.

## Supported markup

### Elements

| Purpose | Elements |
|---|---|
| Sections and headings | `section` `h2` `h3` `h4` |
| Content | `p` `div` `aside` `blockquote` `br` `hr` |
| Figures and disclosures | `figure` `figcaption` `details` `summary` |
| Inline text | `span` `a` `b` `i` `strong` `em` `small` `sup` `sub` `mark` |
| Code and output | `code` `pre` `samp` `kbd` |
| Lists | `ul` `ol` `li` `dl` `dt` `dd` |
| Tables | `table` `caption` `thead` `tbody` `tr` `th` `td` |
| SVG structure | `svg` `g` `defs` `marker` `title` `desc` |
| SVG shapes | `path` `rect` `ellipse` `circle` `line` `polygon` `polyline` |
| SVG text | `text` `tspan` |
| Interaction and insertion | `button` `slot` |

### Attributes

| Purpose | Attributes |
|---|---|
| General | `id` `class` `title` `lang` `dir` `tabindex` |
| Accessibility | `role` `aria-label` `aria-hidden` |
| Links and bindings | `href` `ref` `data-lines` `data-short` |
| Tables | `scope` `colspan` `rowspan` |
| Geometry | `viewBox` `width` `height` `d` `points` `x` `y` `rx` `ry` `x1` `x2` `y1` `y2` `r` `cx` `cy` `transform` |
| Paint | `fill` `stroke` `stroke-width` `stroke-dasharray` `stroke-linecap` `stroke-linejoin` |
| SVG text | `font-size` `text-anchor` `dominant-baseline` |
| Markers | `marker-start` `marker-end` `markerWidth` `markerHeight` `refX` `refY` `orient` |

Supported `role` values are `img`, `group`, `note`, `region`, `presentation`, `list` and `listitem`.
