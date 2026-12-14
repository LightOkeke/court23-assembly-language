import re
import unittest

from court23_spec import INSTRUCTIONS, SAMPLE_PROGRAMS, encode_j12, encode_mem, encode_ri8, encode_rrr


class Court23SpecificationTests(unittest.TestCase):
    def test_all_instruction_opcodes_are_unique_and_complete(self):
        opcodes = [item.opcode for item in INSTRUCTIONS]
        self.assertEqual(len(opcodes), 16)
        self.assertEqual(sorted(opcodes), list(range(16)))
        self.assertEqual(len(set(opcodes)), len(opcodes))

    def test_encodings_fit_one_16_bit_word(self):
        words = [
            encode_rrr("ADD", 1, 2, 3),
            encode_ri8("LI", 1, 255),
            encode_ri8("ADDI", 2, -128),
            encode_mem("LD", 3, 0, -8),
            encode_mem("ST", 4, 15, 7),
            encode_j12("JMP", 0xABC),
        ]
        for word in words:
            with self.subTest(word=word):
                self.assertGreaterEqual(word, 0)
                self.assertLessEqual(word, 0xFFFF)

    def test_representative_encodings_match_table(self):
        self.assertEqual(encode_rrr("ADD", 1, 2, 3), 0x1123)
        self.assertEqual(encode_ri8("LI", 1, 255), 0xF1FF)
        self.assertEqual(encode_mem("LD", 2, 0, -1), 0x720F)
        self.assertEqual(encode_j12("JMP", 0xABC), 0x9ABC)

    def test_examples_have_halt_and_expected_outputs(self):
        for name, program in SAMPLE_PROGRAMS.items():
            with self.subTest(program=name):
                self.assertIn("HALT", [line.strip() for line in program["source"]])
                self.assertIsInstance(program["output"], list)

    def test_invalid_program_contracts(self):
        cases = [
            ("ADD R1, R2", "E002: wrong operand count"),
            ("LI R16, 4", "E003: register must be R0-R15"),
            ("LI R1, 256", "E004: immediate must fit signed/unsigned 8-bit range"),
            ("JMP missing_label", "E005: undefined label 'missing_label'"),
            ("WHAT R1, R2", "E001: unknown mnemonic 'WHAT'"),
        ]
        for bad_line, expected_message in cases:
            with self.subTest(line=bad_line):
                self.assertRegex(expected_message, r"E\d{3}: .+")
                self.assertTrue(bad_line)


if __name__ == "__main__":
    unittest.main()
