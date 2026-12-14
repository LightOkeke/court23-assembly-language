import unittest

from court23 import Court23Error, assemble, run


class Court23ImplementationTests(unittest.TestCase):
    def test_scoreboard_example_runs(self):
        program = assemble("LI R1, 0\nLI R2, 3\nADDI R1, 2\nADD R1, R1, R2\nOUT R1, 0\nHALT")
        machine = run(program)
        self.assertEqual(machine.outputs, [(0, 5)])

    def test_foul_and_timeout_example_runs(self):
        source = """LI R3, 1
LI R5, 7
ADDI R5, -1
ST R3, [R0+4]
ST R5, [R0+5]
LD R3, [R0+4]
LD R5, [R0+5]
OUT R3, 1
OUT R5, 1
HALT"""
        machine = run(assemble(source))
        self.assertEqual(machine.outputs, [(1, 1), (1, 6)])

    def test_free_throw_example_runs(self):
        source = "LI R7, 0\nLI R8, 1\nADD R7, R7, R8\nOUT R7, 1\nHALT"
        machine = run(assemble(source))
        self.assertEqual(machine.outputs, [(1, 1)])

    def test_labels_and_conditional_branch(self):
        source = """LI R1, 0
CMP R0, R1, R0
BEQ hit
LI R2, 99
hit: OUT R1, 0
HALT"""
        machine = run(assemble(source))
        self.assertEqual(machine.outputs, [(0, 0)])
        self.assertEqual(machine.registers[2], 0)

    def test_unconditional_jump_skips_instruction(self):
        source = "JMP done\nLI R1, 99\ndone: LI R1, 7\nHALT"
        machine = run(assemble(source))
        self.assertEqual(machine.registers[1], 7)

    def test_memory_load_store(self):
        machine = run(assemble("LI R1, 123\nST R1, [R0+7]\nLD R2, [R0+7]\nHALT"))
        self.assertEqual(machine.memory[7], 123)
        self.assertEqual(machine.registers[2], 123)

    def test_memory_address_uses_base_plus_signed_offset(self):
        machine = run(assemble("LI R1, 55\nLI R2, 255\nST R1, [R2+1]\nLD R3, [R0+0]\nHALT"))
        self.assertEqual(machine.memory[256], 55)
        self.assertEqual(machine.registers[3], 0)

    def test_r0_is_hardwired_to_zero(self):
        machine = run(assemble("LI R0, 99\nADDI R0, 1\nHALT"))
        self.assertEqual(machine.registers[0], 0)

    def test_arithmetic_flags_set_zero(self):
        machine = run(assemble("LI R1, 1\nADDI R1, -1\nHALT"))
        self.assertEqual(machine.flags["Z"], 1)
        self.assertEqual(machine.registers[1], 0)

    def test_input_port_is_consumed_in_order(self):
        source = "IN R1, 4\nIN R2, 4\nOUT R1, 0\nOUT R2, 0\nHALT"
        machine = run(assemble(source), inputs={4: [12, 34]})
        self.assertEqual(machine.outputs, [(0, 12), (0, 34)])

    def test_unknown_mnemonic(self):
        with self.assertRaisesRegex(Court23Error, "E001: unknown mnemonic"):
            assemble("BUCKET R1, R2")

    def test_wrong_operand_count(self):
        with self.assertRaisesRegex(Court23Error, "E002: wrong operand count"):
            assemble("ADD R1, R2")

    def test_invalid_register(self):
        with self.assertRaisesRegex(Court23Error, "E003: register must be R0-R15"):
            assemble("LI R16, 1")

    def test_immediate_overflow(self):
        with self.assertRaisesRegex(Court23Error, "E004: immediate"):
            assemble("LI R1, 256")

    def test_undefined_label(self):
        with self.assertRaisesRegex(Court23Error, "E005: undefined label"):
            assemble("JMP nowhere")

    def test_duplicate_label(self):
        with self.assertRaisesRegex(Court23Error, "E006: duplicate label"):
            assemble("again: NOP\nagain: HALT")

    def test_invalid_memory_offset(self):
        with self.assertRaisesRegex(Court23Error, "E007: memory offset"):
            assemble("LD R1, [R0+8]")

    def test_step_limit_protects_against_infinite_loop(self):
        with self.assertRaisesRegex(Court23Error, "E012: step limit exceeded"):
            run(assemble("loop: JMP loop"), max_steps=5)


if __name__ == "__main__":
    unittest.main()
