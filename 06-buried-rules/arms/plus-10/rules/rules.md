# Rules

- Write Rust doc comments with three slashes.
- Put LaTeX figures in a `figures/` folder.
- Put R package imports in DESCRIPTION, never in a script.
- Write Helm values in camelCase.
- Use a separate schema for staging tables.
- Write the failing test first and run it, then write the code.
- Measure test coverage before you finish.
- Annotate test functions, including `-> None`.
- Give every `parametrize` its `ids=`.
- Run Python tools through `uv run`.
- Compare data frames with `assert_frame_equal`, never `==`.
- Put Java constants at the top of the class.
- Keep CSS custom properties in one file.
- Give each Quarto document a `title` and a `date`.
- Use `renv` for R projects that will be shared.
- Record the genome build in every BED file name.
