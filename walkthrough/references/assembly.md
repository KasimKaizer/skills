# Assembly and delivery

Work in a private directory under the OS temporary directory. Keep the lesson, evidence, temporary assets and draft there. Use the skill's assembler, not the target project's toolchain.

Compose the narrative in lesson.html. Use structured records for shared excerpts, trace states, questions and references. Give each shared item one stable identifier. Use a record wherever its value must agree across views. Use the assembler's built-in help for the current record format and examples.

Reuse the supplied presentation and interaction mechanisms. Use custom SVG and isolated, author-written demonstrations when the subject requires them. Pass repository content only as inert data, encoded for its destination. Keep target text out of executable code and styles. Bind it through text and data fields, never as raw markup. Do not embed tracking or unexpected requests.

Run the skill's scripts/assemble.py with Python 3. Use check <workspace> to find input errors and build <workspace> --output <draft> to validate and assemble. Correct errors at their source. Give both reviewers the same completed file.

Keep the target unchanged until publication. Copy only the approved HTML bytes to docs/walkthrough/ at the target repository root, or the user's chosen destination. Ask where to save if there is no writable repository. Use a descriptive kebab-case subject, abbreviated commit, range or PR identifier. Add -2, -3 and so on for automatic name collisions. Confirm replacement of a named existing file unless already requested.

Preserve the previous file on failure. Leave Git configuration, staging and commits untouched. Discard temporary inputs when finished. Retain an incomplete draft only at the reported temporary path.
