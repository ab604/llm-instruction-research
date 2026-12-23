# Rules

- Write the failing test first and run it, then write the code.
- Measure test coverage before you finish.
- Annotate test functions, including `-> None`.
- Give every `parametrize` its `ids=`.
- Run Python tools through `uv run`.
- Compare data frames with `assert_frame_equal`, never `==`.
