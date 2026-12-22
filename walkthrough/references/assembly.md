# Assembly and delivery

Work in a private directory under the OS temporary directory. Keep the lesson, evidence, temporary assets and draft there. Use the skill's assembler, not the target project's toolchain.

Write the narrative in lesson.html. Use records.json as the source of shared terms, values, excerpts, trace states and questions. Reference each fact by ID wherever views must agree. Consult the project's glossary when available.

Reuse the supplied presentation and interaction mechanisms. Use custom SVG and isolated, author-written demonstrations when the subject requires them. Pass repository content only as inert data, encoded for its destination. Keep target text out of executable code and styles. Bind it through text and data fields, never as raw markup. Do not embed tracking or unexpected requests.

Run Python 3 on scripts/assemble.py relative to this skill. See --help for examples. Run check <workspace>, then build <workspace> --output <workspace>/draft.html. Correct errors at their source. A passing check validates structure, not the behavior you describe.

Keep the target unchanged until publication. From the repository root, create docs/walkthrough/ if needed and run publish <reviewed-draft> --output docs/walkthrough/<name>.html. Use a kebab-case subject, abbreviated commit, range or PR identifier. Use --auto for automatic names (-2, -3, …), --replace only for confirmed replacement and --external only for a user-chosen external destination. Ask where to save without a writable repository.

Preserve the previous file on failure. Leave Git configuration, staging and commits untouched. Discard temporary inputs when finished. Retain an incomplete draft only at the reported temporary path.
