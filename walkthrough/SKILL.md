---
name: walkthrough
description: Explore a software project or change through an interactive, diagram-rich HTML walkthrough.
disable-model-invocation: true
---

# Walkthrough

Equip a junior engineer to work independently with the subject. Assume programming fundamentals and no prior knowledge of this implementation.

Use these questions to guide the investigation, not as required headings:

1. **Understanding.** What is the reader looking at, how does it work, and why is it designed this way?
2. **Verification.** What should the reader expect, and how can they independently verify it?
3. **Ownership.** What must the reader understand to use, investigate, modify, or extend it safely?

## 1. Establish the subject

Resolve the supplied target. If omitted, use an unambiguous subject from the conversation or ask. If access or evidence cannot support a useful account, report the blocker without publishing. Follow references/evidence.md to identify the snapshot, comparison baseline, scope, and available evidence before drafting.

## 2. Trace the implementation

Explain the subject in its surrounding context. Trace relevant paths, transformations, contracts, and decisions. Record shared terms and facts as they emerge. For changes, establish the previous state and explain the consequences of the difference.

Account for the main case, meaningful alternatives and failures, and what the reader can verify. Explain discrepancies and their consequences. Leave investigation and resolution to a separate review.

## 3. Compose the walkthrough

Read references/writing.md and references/diagrams.md. Build each section around a practical question.

Open with a concrete example and its observable effect. Carry it through the important transformations. Explain unfamiliar concepts through their use in the implementation. Vary inputs, conditions, or design assumptions to help the reader reason about the consequences independently.

Let the subject's scope and complexity determine the walkthrough's length and depth. Cover what independent ownership requires, however extensive. Map broad subjects before exploring their mechanisms and interactions. Show where to investigate a failure or make a change, what to preserve, and how to check the result.

Use references/design.md for presentation and interaction. Follow references/assembly.md to build a complete draft in a private temporary workspace. Before review, connect each key explanation to the relevant figure, evidence, and source where available.

## 4. Validate independently

Send the same stable draft to two fresh-context subagents in parallel. Give each the audience and only its brief and supporting reference:

- Editor: references/editorial-pass.md and references/writing.md.
- Visual reviewer: references/visual-qa.md and references/design.md.

Reconcile corrections with the evidence. After changes, have the relevant reviewers recheck affected material, including layout changes caused by edits. Retry unavailable reviewers with an alternative. If either pass remains incomplete or a material defect remains, keep the draft in the OS temporary directory and report its path and outstanding checks.

## 5. Publish

Recheck mutable inputs. If they changed, refresh affected content and repeat affected checks, or identify the exact earlier snapshot and disclose the difference. Block publication if the evidence cannot support a coherent account.

Publish only the reviewed bytes as directed in references/assembly.md. Return the absolute path, subject, revision or snapshot, validation status, and material limitations.
