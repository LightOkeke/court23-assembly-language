"""Reference data and encoding helpers for the Court 23 Module 1 specification."""

from dataclasses import dataclass


MASK4 = 0xF
MASK8 = 0xFF
MASK12 = 0xFFF


@dataclass(frozen=True)
class Instruction:
    mnemonic: str
    opcode: int
    fmt: str


INSTRUCTIONS = (
    Instruction("NOP", 0x0, "RRR"),
    Instruction("ADD", 0x1, "RRR"),
    Instruction("SUB", 0x2, "RRR"),
    Instruction("AND", 0x3, "RRR"),
    Instruction("OR", 0x4, "RRR"),
    Instruction("XOR", 0x5, "RRR"),
    Instruction("ADDI", 0x6, "RI8"),
    Instruction("LD", 0x7, "MEM"),
    Instruction("ST", 0x8, "MEM"),
    Instruction("JMP", 0x9, "J12"),
    Instruction("BEQ", 0xA, "J12"),
    Instruction("CMP", 0xB, "RRR"),
    Instruction("IN", 0xC, "IO8"),
    Instruction("OUT", 0xD, "IO8"),
    Instruction("HALT", 0xE, "RRR"),
    Instruction("LI", 0xF, "RI8"),
)

OPCODES = {item.mnemonic: item for item in INSTRUCTIONS}


def signed(value: int, bits: int) -> int:
    limit = 1 << (bits - 1)
    return value if value < limit else value - (1 << bits)


def encode_rrr(mnemonic: str, rd: int, rs1: int, rs2: int) -> int:
    item = OPCODES[mnemonic]
    return (item.opcode << 12) | ((rd & MASK4) << 8) | ((rs1 & MASK4) << 4) | (rs2 & MASK4)


def encode_ri8(mnemonic: str, rd: int, imm: int) -> int:
    item = OPCODES[mnemonic]
    return (item.opcode << 12) | ((rd & MASK4) << 8) | (imm & MASK8)


def encode_mem(mnemonic: str, r: int, base: int, offset: int) -> int:
    item = OPCODES[mnemonic]
    return (item.opcode << 12) | ((r & MASK4) << 8) | ((base & MASK4) << 4) | (offset & MASK4)


def encode_j12(mnemonic: str, address: int) -> int:
    item = OPCODES[mnemonic]
    return (item.opcode << 12) | (address & MASK12)


SAMPLE_PROGRAMS = {
    "scoreboard_points": {
        "source": [
            "LI R1, 0",
            "LI R2, 3",
            "ADDI R1, 2",
            "ADD R1, R1, R2",
            "OUT R1, 0",
            "HALT",
        ],
        "output": [5],
    },
    "fouls_and_timeouts": {
        "source": [
            "LI R3, 1",
            "LI R5, 7",
            "ADDI R5, -1",
            "ST R3, [R0+4]",
            "ST R5, [R0+5]",
            "LD R3, [R0+4]",
            "LD R5, [R0+5]",
            "OUT R3, 1",
            "OUT R5, 1",
            "HALT",
        ],
        "output": [1, 6],
    },
    "free_throw_event": {
        "source": [
            "LI R7, 0",
            "LI R8, 1",
            "ADD R7, R7, R8",
            "OUT R7, 1",
            "HALT",
        ],
        "output": [1],
    },
}

