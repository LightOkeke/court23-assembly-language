# Court 23 Custom Assembly Language

This folder contains the Court 23 Final Project Modules 1 and 2 submission:

- `Court23_Custom_ASM_Specification.docx` — editable language specification.
- `court23_spec.py` — reference instruction metadata and encoding helpers.
- `court23.py` — runnable two-pass assembler and Court 23 interpreter/simulator.
- `examples/` — three runnable basketball programs from Module 1.
- `tests/test_court23_spec.py` — Module 1 encoding/specification tests.
- `tests/test_court23_implementation.py` — Module 2 implementation and invalid-input tests.
- `PROGRESS_REPORT.md` — proof-of-concept results, completed work, deviations, and remaining work.

## Run all automated tests

```bash
python -m unittest discover -s tests -v
```

The current result is 23 passing tests.

## Run the examples

From this folder:

```bash
python court23.py examples/scoreboard_points.c23
python court23.py examples/fouls_and_timeouts.c23
python court23.py examples/free_throw_event.c23
```

The simulator prints the port outputs and the nonzero registers. Expected outputs are:

- scoreboard example: port 0 emits `5`;
- foul and timeout example: port 1 emits `1`, then `6`;
- free-throw example: port 1 emits `1`.

## Run an input-port program

`IN` reads queued values from an input port. Supply values with `PORT=VALUE`:

```bash
python court23.py my_program.c23 --input 4=12 --input 4=34
```

The assembler performs two passes for labels and reports required diagnostics such as E001 through E009. The simulator also reports E010 for an invalid program counter, E011 for an unsupported opcode, and E012 when the step limit is exceeded.

## Sources and collaboration acknowledgement

The language design and implementation are original for this project and follow the assignment readings, *Final Project Module 1: Custom ASM Language Design* and *Final Project Module 2: Implementation*. No external code was copied. The author should add group-member names and describe each person’s contribution before submitting.

