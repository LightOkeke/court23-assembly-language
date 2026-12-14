# Court 23 Module 2 Progress Report

## Proof-of-concept demonstration

The Court 23 assembler and simulator were run from the project folder using:

```bash
python court23.py examples/scoreboard_points.c23
python court23.py examples/fouls_and_timeouts.c23
python court23.py examples/free_throw_event.c23
```

Observed results:

```text
scoreboard_points.c23
  port 0: 5

fouls_and_timeouts.c23
  port 1: 1
  port 1: 6

free_throw_event.c23
  port 1: 1
```

The outputs match the Module 1 expected outputs.

## Completed work

- Implemented a two-pass Court 23 assembler with labels and comments.
- Implemented all 16 instructions from the approved core instruction set.
- Implemented 16-bit registers, hard-wired R0, flags, 16-bit memory, PC control flow, input ports, and output ports.
- Implemented the three Module 1 basketball examples as runnable `.c23` files.
- Added 18 implementation tests and retained 5 Module 1 specification tests, for 23 passing tests total.
- Added invalid-input tests for unknown instructions, wrong operands, invalid registers, immediate overflow, undefined labels, duplicate labels, invalid memory offsets, and infinite loops.
- Added command-line run instructions and input-port support.

## Design decisions and deviations

- Court 23 is implemented as a Python assembler/interpreter so it can run without MARS or external packages.
- The simulator uses a default input value of zero when an input port queue is empty.
- Output is represented as `(port, value)` pairs so scoreboard and event-log output remain distinguishable.
- Module 1's memory format allows offsets from -8 through +7. The foul/timeout example was corrected from offsets +20/+21 to valid offsets +4/+5; this does not change its expected output.
- The current implementation is an interpreter and does not yet emit a separate binary file; it does assemble every instruction into a 16-bit word internally before execution.

## Blocked work

No blocking issues remain for the Module 2 proof of concept. The implementation runs with the standard Python runtime and has no third-party dependency.

## Remaining work

- Add a separate `.c23b` binary-output mode if the course requires saved machine-code files.
- Add a richer basketball event model for player names, quarters, shot-clock rules, and possession tracking.
- Add a debugger or trace mode showing each fetched instruction and register change.
- Add collaborator names and contribution descriptions before submission.

## Collaboration and sources

The Court 23 design and implementation are original project work based on the course readings for Final Project Modules 1 and 2. Add all group members and their specific contributions before submitting.

