---
name: walkthrough
description: Explore a software project or change through an interactive, diagram-rich HTML walkthrough.
disable-model-invocation: true
---

# Walkthrough

Equip a junior engineer to work independently. Assume programming fundamentals but no knowledge of this implementation.

Investigate these questions without prescribing headings:

1. **Understanding.** How does this implementation work, and why this design?
2. **Verification.** What results should readers expect and how can they check them?
3. **Ownership.** What must the reader understand to use, investigate, modify, or extend it safely?

## 1. Establish the subject

Use the supplied target or an unambiguous subject from the conversation. Ask if unclear. Follow references/evidence.md to establish scope, snapshot, comparison baseline and available evidence. If evidence is insufficient, report the blocker without publishing.

## 2. Trace the implementation

Follow a concrete input through the surrounding code. Record decisions, state changes and the observable result. Track shared terms and facts as you go. Distinguish successive versions of the same state. Identify the relationships readers need to see.

Trace meaningful alternatives and failures. For changes, establish what happened before and why the difference matters. Explain discrepancies without turning the walkthrough into a code review.

## 3. Compose the walkthrough

Read references/writing.md and references/diagrams.md. Build each section around a practical question.

Open with the example and its effect. Explain why each step works and what would change under different conditions.

Let the subject's scope and complexity determine the walkthrough's length and depth. Cover what independent ownership requires, however extensive. Map broad subjects before exploring their mechanisms and interactions. Show how to distinguish possible causes of a failure, where to make a change, what to preserve and how to verify it.

Use references/design.md for presentation and interaction. Build a private draft following references/assembly.md. Link key explanations to figures and evidence.

Check consequential claims, failure paths, change advice and quiz answers against the implementation. Check each step's highlighted statements, timing, state and result against the path you traced. Use inspection context alone when you cannot establish which statements ran.

## 4. Validate independently

Send the same stable draft to two fresh-context subagents in parallel. Give each the audience and only its brief and supporting reference:

- Editor: references/editorial-pass.md and references/writing.md.
- Visual reviewer: references/visual-qa.md and references/design.md.

Resolve findings against the evidence. Correct material defects and have reviewers recheck affected content and layout. Allow one further focused correction and recheck only for a clear remaining blocker. Replace unavailable reviewers. If required checks or material issues remain open, keep the draft in the OS temporary directory. Report its path and outstanding issues.

## 5. Publish

Recheck mutable inputs. If they changed, refresh affected content and repeat affected checks, or identify the exact earlier snapshot and disclose the difference. Block publication if the evidence cannot support a coherent account.

Publish only the reviewed bytes as directed in references/assembly.md. Return the absolute path, subject, revision or snapshot, validation status, and material limitations.
