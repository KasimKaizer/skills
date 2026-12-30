# Writing

Write for a junior engineer who knows how to program but has never seen this implementation. Aim for an explanation a tired colleague can follow on the first read.

## Choose what comes next

Before drafting a difficult section, decide what the reader should be able to explain or do by the end. If the result is surprising, try finishing this thought in your private notes: “The reader can explain why … even though …” Give the reader the smallest real example that makes the answer visible.

Order the explanation around what the reader needs next. For a failure, start with the symptom and the clue that distinguishes its causes. For a change, show how the same input behaves before and after. Follow the history when one decision explains the next.

Give each heading a point. Carry a concrete detail across paragraphs so the reader can see why one step depends on the last. For instance, a path in the output of one command can become the argument to the next. After a long explanation, remind the reader where the example stands before going deeper.

Put the facts readers need to compare side by side. At a turning point, show what changed and what stayed the same. Follow the example through to the result so readers can account for it.

Keep details that explain a decision or help the reader check it. Put lookup material, such as a full list of options, nearby so it doesn’t interrupt the example. Keep any exception that changes the answer beside the claim it qualifies.

## Explain the reasoning

Before showing an excerpt, make the question it answers clear. Often the result alone raises the question. Name who does what, what changes and why that matters.

For example, “Apply edits in reverse order” describes the procedure. Give the reason: “Each position refers to the original text. If you shorten the first word, the later words move. Start at the right so the positions you still need stay valid.”

### Show why the order matters

In this simplified example, “The shop applies the discount before it checks for free shipping” gives the call order. Show what would break if you swapped the calls:

> Your cart comes to $52. The shop offers free shipping on orders of $50 or more, but when you apply a $5 coupon, a shipping charge appears.
>
> The shop checks the price after discounts. The coupon brings your order down to $47, just below the cutoff. If the shop checked the original $52 instead, you’d get free shipping on a $47 order.

### Give a technical distinction a purpose

To explain why a program checks a file twice, start with what can change during a read:

> While the program reads `settings.json`, your editor replaces the file with a new version. The name `settings.json` now refers to the new file. The open file descriptor still refers to the old one.
>
> `fstat` tells the program about the file it has open. To find out whether the name still points to that file, the program opens `settings.json` again and compares the file identities. Another save can still happen after the comparison.

The two versions of the file give the reader a reason to distinguish the name from the descriptor. The last sentence tells them how far to trust the check.

## Make the first reading count

Use the implementation’s names in prose, figures and feedback. Explain an unfamiliar term before the reader needs it to follow an argument. Keep exact symbols, literal output and source formatting. Label simplified examples.

Use everyday words and the present tense. Address the reader as “you”. Put a condition before the action it governs. Keep “only” and “not” next to the words they modify. If a pronoun could name two things, name the one you mean.

Introduce one difficult idea at a time. Replace strings of nouns with a sentence that names the actor and the action. Vary sentence length. Keep a cause and its consequence together when that reads naturally.

Read the passage straight through. Replace announcements about what comes next with the observation that leads there. Cut empty introductions, vague claims and repeated conclusions. Link to the relevant definition, figure or source by name.

After rewriting, check that the reader can still predict the same result under the same conditions. Pay particular attention to quantities, timing, negatives and the limits of each guarantee.
