"""Court 23 assembler and simulator.

The implementation follows the Module 1 specification: every instruction is
one 16-bit word, labels are resolved in two passes, and the simulator exposes
registers, memory, flags, input ports, and output ports.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from court23_spec import (
    INSTRUCTIONS,
    MASK4,
    MASK8,
    OPCODES,
    encode_j12,
    encode_mem,
    encode_ri8,
    encode_rrr,
)


WORD_MASK = 0xFFFF
MEMORY_SIZE = 0x10000
PROGRAM_LIMIT = 0x1000
REGISTER_RE = re.compile(r"^R(\d+)$", re.IGNORECASE)
LABEL_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class Court23Error(Exception):
    """Assembler or simulator error with a required diagnostic code."""

    def __init__(self, code: str, message: str, line_no: int | None = None):
        self.code = code
        self.message = message
        self.line_no = line_no
        prefix = f"line {line_no}: " if line_no is not None else ""
        super().__init__(f"{prefix}{code}: {message}")


@dataclass
class Program:
    words: list[int]
    labels: dict[str, int]
    source_lines: list[str]


@dataclass
class Machine:
    registers: list[int] = field(default_factory=lambda: [0] * 16)
    memory: list[int] = field(default_factory=lambda: [0] * MEMORY_SIZE)
    flags: dict[str, int] = field(default_factory=lambda: {"Z": 0, "N": 0, "C": 0, "V": 0})
    pc: int = 0
    halted: bool = False
    outputs: list[tuple[int, int]] = field(default_factory=list)
    inputs: dict[int, list[int]] = field(default_factory=dict)

    def read_register(self, index: int) -> int:
        return 0 if index == 0 else self.registers[index]

    def write_register(self, index: int, value: int) -> None:
        if index != 0:
            self.registers[index] = value & WORD_MASK


def _error(code: str, message: str, line_no: int) -> Court23Error:
    return Court23Error(code, message, line_no)


def _strip_comment(line: str) -> str:
    return line.split(";", 1)[0].strip()


def _split_operands(text: str) -> list[str]:
    return [part.strip() for part in text.split(",")] if text.strip() else []


def _parse_register(token: str, line_no: int) -> int:
    match = REGISTER_RE.fullmatch(token.strip())
    if not match or int(match.group(1)) > 15:
        raise _error("E003", "register must be R0-R15", line_no)
    return int(match.group(1))


def _parse_number(token: str, line_no: int) -> int:
    try:
        return int(token.strip(), 0)
    except ValueError as exc:
        raise _error("E009", "invalid operand syntax", line_no) from exc


def _parse_imm(token: str, line_no: int, minimum: int, maximum: int) -> int:
    value = _parse_number(token, line_no)
    if not minimum <= value <= maximum:
        raise _error("E004", "immediate must fit signed/unsigned 8-bit range", line_no)
    return value


def _parse_memory(token: str, line_no: int) -> tuple[int, int]:
    match = re.fullmatch(r"\[\s*(R\d+)\s*([+-])\s*(0x[0-9a-fA-F]+|\d+)\s*\]", token.strip())
    if not match:
        raise _error("E009", "invalid operand syntax", line_no)
    base = _parse_register(match.group(1), line_no)
    amount = int(match.group(3), 0)
    offset = amount if match.group(2) == "+" else -amount
    if not -8 <= offset <= 7:
        raise _error("E007", "memory offset must be between -8 and 7", line_no)
    return base, offset


def _parse_label_or_address(token: str, labels: dict[str, int], line_no: int) -> int:
    if LABEL_RE.fullmatch(token.strip()):
        if token.lower() not in labels:
            raise _error("E005", f"undefined label '{token}'", line_no)
        value = labels[token.lower()]
    else:
        value = _parse_number(token, line_no)
    if not 0 <= value <= 0xFFF:
        raise _error("E008", "jump target is outside 12-bit address range", line_no)
    return value


def _check_count(mnemonic: str, operands: list[str], expected: int, line_no: int) -> None:
    if len(operands) != expected:
        raise _error("E002", f"wrong operand count for {mnemonic}; expected {expected}", line_no)


def _assemble_line(mnemonic: str, operands: list[str], labels: dict[str, int], line_no: int) -> int:
    if mnemonic not in OPCODES:
        raise _error("E001", f"unknown mnemonic '{mnemonic}'", line_no)
    fmt = OPCODES[mnemonic].fmt
    if mnemonic in {"NOP", "HALT"}:
        _check_count(mnemonic, operands, 0, line_no)
        return encode_rrr(mnemonic, 0, 0, 0)
    if fmt == "RRR":
        _check_count(mnemonic, operands, 3, line_no)
        rd = _parse_register(operands[0], line_no)
        rs1 = _parse_register(operands[1], line_no)
        rs2 = _parse_register(operands[2], line_no)
        if mnemonic == "CMP" and rd != 0:
            raise _error("E003", "CMP destination must be R0", line_no)
        return encode_rrr(mnemonic, rd, rs1, rs2)
    if fmt == "RI8":
        _check_count(mnemonic, operands, 2, line_no)
        rd = _parse_register(operands[0], line_no)
        minimum, maximum = (0, 255) if mnemonic == "LI" else (-128, 127)
        imm = _parse_imm(operands[1], line_no, minimum, maximum)
        return encode_ri8(mnemonic, rd, imm)
    if fmt == "MEM":
        _check_count(mnemonic, operands, 2, line_no)
        register = _parse_register(operands[0], line_no)
        base, offset = _parse_memory(operands[1], line_no)
        return encode_mem(mnemonic, register, base, offset)
    if fmt == "J12":
        _check_count(mnemonic, operands, 1, line_no)
        address = _parse_label_or_address(operands[0], labels, line_no)
        return encode_j12(mnemonic, address)
    if fmt == "IO8":
        _check_count(mnemonic, operands, 2, line_no)
        register = _parse_register(operands[0], line_no)
        port = _parse_imm(operands[1], line_no, 0, 255)
        return encode_ri8(mnemonic, register, port)
    raise _error("E009", "invalid operand syntax", line_no)


def _line_parts(line: str, line_no: int) -> tuple[str | None, str | None, list[str]]:
    text = _strip_comment(line)
    if not text:
        return None, None, []
    label = None
    if ":" in text:
        possible, text = text.split(":", 1)
        label = possible.strip()
        if not LABEL_RE.fullmatch(label):
            raise _error("E009", "invalid operand syntax", line_no)
        text = text.strip()
    if not text:
        return label, None, []
    parts = text.split(None, 1)
    mnemonic = parts[0].upper()
    operands = _split_operands(parts[1] if len(parts) == 2 else "")
    return label, mnemonic, operands


def assemble(source: str | Iterable[str]) -> Program:
    lines = source.splitlines() if isinstance(source, str) else list(source)
    labels: dict[str, int] = {}
    parsed: list[tuple[int, str | None, str | None, list[str]]] = []
    address = 0
    for line_no, line in enumerate(lines, start=1):
        label, mnemonic, operands = _line_parts(line, line_no)
        if label:
            key = label.lower()
            if key in labels:
                raise _error("E006", f"duplicate label '{label}'", line_no)
            labels[key] = address
        parsed.append((line_no, label, mnemonic, operands))
        if mnemonic:
            address += 1
            if address > PROGRAM_LIMIT:
                raise _error("E008", "program exceeds 12-bit address range", line_no)
    words: list[int] = []
    for line_no, _, mnemonic, operands in parsed:
        if mnemonic:
            words.append(_assemble_line(mnemonic, operands, labels, line_no))
    return Program(words=words, labels=labels, source_lines=lines)


def _signed8(value: int) -> int:
    return value if value < 128 else value - 256


def _signed4(value: int) -> int:
    return value if value < 8 else value - 16


def _set_logic_flags(machine: Machine, value: int) -> None:
    value &= WORD_MASK
    machine.flags["Z"] = int(value == 0)
    machine.flags["N"] = int(bool(value & 0x8000))
    machine.flags["C"] = 0
    machine.flags["V"] = 0


def _set_arithmetic_flags(machine: Machine, left: int, right: int, result: int, subtract: bool = False) -> None:
    result &= WORD_MASK
    machine.flags["Z"] = int(result == 0)
    machine.flags["N"] = int(bool(result & 0x8000))
    if subtract:
        machine.flags["C"] = int(left >= right)
        machine.flags["V"] = int(((left ^ right) & (left ^ result) & 0x8000) != 0)
    else:
        machine.flags["C"] = int(left + right > WORD_MASK)
        machine.flags["V"] = int((~(left ^ right) & (left ^ result) & 0x8000) != 0)


def step(machine: Machine, words: list[int]) -> None:
    if machine.halted:
        return
    if not 0 <= machine.pc < len(words):
        raise Court23Error("E010", "program counter left loaded program")
    word = words[machine.pc]
    opcode = (word >> 12) & 0xF
    item = INSTRUCTIONS[opcode]
    mnemonic = item.mnemonic
    a = (word >> 8) & MASK4
    b = (word >> 4) & MASK4
    c = word & MASK4
    next_pc = machine.pc + 1
    left = machine.read_register(b)
    right = machine.read_register(c)
    if mnemonic == "NOP":
        pass
    elif mnemonic == "ADD":
        result = left + right
        machine.write_register(a, result)
        _set_arithmetic_flags(machine, left, right, result)
    elif mnemonic == "SUB":
        result = left - right
        machine.write_register(a, result)
        _set_arithmetic_flags(machine, left, right, result, subtract=True)
    elif mnemonic in {"AND", "OR", "XOR"}:
        result = {"AND": left & right, "OR": left | right, "XOR": left ^ right}[mnemonic]
        machine.write_register(a, result)
        _set_logic_flags(machine, result)
    elif mnemonic == "ADDI":
        immediate = _signed8(word & MASK8)
        old_value = machine.read_register(a)
        result = old_value + immediate
        machine.write_register(a, result)
        _set_arithmetic_flags(machine, old_value, immediate & WORD_MASK, result)
    elif mnemonic == "LI":
        value = word & MASK8
        machine.write_register(a, value)
        _set_logic_flags(machine, value)
    elif mnemonic in {"LD", "ST"}:
        address = (machine.read_register(b) + _signed4(c)) & WORD_MASK
        if mnemonic == "LD":
            machine.write_register(a, machine.memory[address])
        else:
            machine.memory[address] = machine.read_register(a)
    elif mnemonic in {"JMP", "BEQ"}:
        if mnemonic == "JMP" or machine.flags["Z"]:
            next_pc = word & 0xFFF
    elif mnemonic == "CMP":
        _set_arithmetic_flags(machine, left, right, left - right, subtract=True)
    elif mnemonic == "IN":
        port = word & MASK8
        queue = machine.inputs.setdefault(port, [])
        value = queue.pop(0) if queue else 0
        machine.write_register(a, value)
        _set_logic_flags(machine, value)
    elif mnemonic == "OUT":
        machine.outputs.append((word & MASK8, machine.read_register(a)))
    elif mnemonic == "HALT":
        machine.halted = True
    else:
        raise Court23Error("E011", f"unsupported opcode 0x{opcode:X}")
    machine.pc = next_pc
    machine.registers[0] = 0


def run(program: Program | list[int], inputs: dict[int, list[int]] | None = None, max_steps: int = 100_000) -> Machine:
    words = program.words if isinstance(program, Program) else program
    machine = Machine(inputs={port: list(values) for port, values in (inputs or {}).items()})
    for _ in range(max_steps):
        if machine.halted:
            return machine
        step(machine, words)
    raise Court23Error("E012", f"step limit exceeded ({max_steps})")


def assemble_file(path: str | Path) -> Program:
    return assemble(Path(path).read_text(encoding="utf-8"))


def _parse_input_args(values: list[str]) -> dict[int, list[int]]:
    result: dict[int, list[int]] = {}
    for item in values:
        try:
            port_text, value_text = item.split("=", 1)
            port = int(port_text, 0)
            value = int(value_text, 0)
        except ValueError as exc:
            raise Court23Error("E009", "input must use PORT=VALUE syntax") from exc
        result.setdefault(port, []).append(value & WORD_MASK)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Assemble and run a Court 23 program.")
    parser.add_argument("source", help="path to a .c23 source file")
    parser.add_argument("--input", action="append", default=[], metavar="PORT=VALUE", help="provide an input-port value")
    parser.add_argument("--max-steps", type=int, default=100000)
    args = parser.parse_args(argv)
    try:
        program = assemble_file(args.source)
        machine = run(program, _parse_input_args(args.input), max_steps=args.max_steps)
    except Court23Error as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("Court 23 program halted successfully")
    print(f"Instructions: {len(program.words)}")
    print("Outputs:")
    for port, value in machine.outputs:
        print(f"  port {port}: {value}")
    print("Registers:")
    for index, value in enumerate(machine.registers):
        if value or index == 0:
            print(f"  R{index}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

