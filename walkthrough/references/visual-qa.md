# Visual validation

Inspect the rendered walkthrough in a browser. Exercise the artifact as a reader would, including navigation, execution traces, source synchronization, expandable explanations, and knowledge checks.

## Inspect every diagram

Establish the question each figure answers. Determine whether the rendered figure communicates the intended relationship, behavior, or transformation.

Check that:

- Every meaningful element is identifiable.
- Labels remain unobstructed. Measure essential text at the displayed scale, including SVG transforms. Anything below 12 CSS px needs correction.
- Connections have recognizable origins, destinations, and directions.
- Intersections cannot reasonably be mistaken for connections.
- Connectors do not pass behind unrelated elements.
- Arrowheads and annotations remain visible.
- Grouping and containment communicate accurate relationships.
- Visual emphasis identifies the intended subject.
- Color-independent cues preserve essential meaning.
- Corresponding elements remain recognizable across comparisons.
- Captions and source excerpts agree with the figure.

## Inspect the reading experience

Examine the document at representative desktop and narrow viewport sizes. Check typography, spacing, hierarchy, alignment, contrast, overflow, and layout stability.

Scroll through the article with the Contents sidebar visible. Does it stay in view? Check that diagrams, tables and output that fit are centered in the article column. Standalone listings should use the available width before readers need to scroll sideways.

Check each step against its visible source, including skipped branches. Advance near the bottom of a phone screen. Can you see the operation and result together? Check that readers can discover and reach offscreen content. Exercise available alternate inputs. Direct step links reveal the named step without advancing execution. Resize during inspection and return by keyboard. Check the reading path without JavaScript.

Inspect suspected overlaps at the affected viewport size. Check whether the rendered text is obscured or difficult to read. Text boxes can intersect without touching glyphs. Record what you see. Unresolved overlaps, clipped information and illegible labels block clearance.

## Report findings

For each defect, identify the affected section or figure, the visible problem, its consequence for the reader, and a suggested correction. Include a screenshot or reproduction sequence where it helps locate the problem.

Report the artifact as ready only when all required checks have been completed and material defects have been addressed.
