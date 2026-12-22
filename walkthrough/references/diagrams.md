# Diagrams

Teach through diagrams. A reader should be able to follow the central mechanics of the implementation through its figures, labels, and captions.

## Decide what to show

Start with the question the reader needs answered. Identify the relationship, transformation, decision, or change that answers it. Show how the central mechanisms work. Use tables to compare values and diagrams to show relationships that readers would otherwise have to reconstruct.

Use multiple views of the same implementation when each answers a different question. Keep each view focused enough that the reader can identify its subject and follow its relationships without searching through unrelated detail.

Ground every implementation claim in the available evidence. Distinguish possible behavior, observed execution, and illustrative models.

## Compose the figure

Place information the reader must consider together close together. Use alignment, proximity, grouping, and enclosure to communicate relationships.

Establish a clear reading direction. Give the most important relationship or change the strongest visual emphasis. Keep supporting information legible but visually subordinate.

Use space to separate unrelated concepts and connect related ones. Allocate space according to the information being communicated.

Preserve the identity and position of unchanged elements across related figures, execution steps, and comparisons.

## Label the implementation

Name elements directly. Use the same terminology in diagrams, source excerpts, captions, and explanations.

Label branches with their outcomes. Show what each path skips and where paths rejoin. Make direction unambiguous.

Explain unfamiliar notation through local annotations or a concise key. Make the reader's primary path through the figure understandable without repeatedly consulting a legend.

## Route connections

Arrange elements to reduce crossings before adjusting spacing and connector geometry.

Prefer direct routes. Keep connectors and arrowheads clear of unrelated elements and labels. Route feedback paths around the main flow while preserving their actual direction.

When a crossing is unavoidable, make the intersection visually distinct from a connection. Prefer a clear crossing angle over nearly parallel overlapping lines.

Use straight, curved, or orthogonal connectors according to the relationships and available space.

## Explain transformations

Show concrete values and intermediate states. Identify who reads which version, when, and what changes or stays untouched. Distinguish resource lifetime from bookkeeping, and internal results from observable effects.

Distinguish conceptual representations from physical runtime representations.

When comparing states, align corresponding elements and emphasize meaningful differences.

## Manage complexity

When a figure becomes difficult to read, divide it into complementary views or disclose additional detail through navigation. Preserve the relationships that connect the views.

At the rendered size, aim for 14–16 CSS px for primary labels and 12–14 for supporting labels. Essential text must be at least 12 CSS px. Reflow for narrow screens first. If separate views would lose the relationship, preserve a readable size and make local scrolling or enlargement apparent.

## Interpret the figure

Follow each figure with a concise interpretation. Explain the action or relationship the reader should notice, why it matters, and how it relates to the implementation.

Refer to the elements by the names displayed in the figure. Use prose to communicate reasoning and consequences the figure cannot express on its own.

## Choose a view

- Where does a responsibility live? Use a context, deployment, module, dependency, type or entity map. A directory tree shows location, not execution.
- What happens next? Use a sequence for one scenario, a flowchart for decisions, or a state machine for valid transitions. Label guards, failures, and recovery. A static call graph shows possibilities, not a recorded run.
- What changed in the data? Show concrete records, intermediate mappings, a data structure, memory relationships, or bytes. Distinguish names, values, references and permissions.
- What overlaps or crosses a boundary? Use lanes, timelines, ownership or trust boundaries. Show measured duration only with timing evidence. Distinguish ordering from causation.
- What did a change affect? Align before and after views. Identify what stayed the same. Use a diff for local edits, an impact map for downstream effects, or a decision comparison for trade-offs.

Use a notation accurately or explain the conventions of a sketch. Mark omissions that could change the conclusion. For example, show two names pointing to one list to explain aliasing. To explain a copy, keep the original in place and add a second list. Two identical value dumps conceal the distinction.

For a retry, show the failed request and the successful attempt in sequence. Use a separate state view if the question is whether the operation can retry after cancellation.
