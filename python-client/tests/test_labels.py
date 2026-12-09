"""Enumeration parsing for the shapes the backend catalog hands over."""

import unittest

from mip.labels import enumeration_code_for_label
from mip.labels import enumeration_codes
from mip.labels import enumeration_labels
from mip.labels import resolve_level_code
from mip.variables import Variable

DTO_ENUMS = [{"code": "1", "label": "Male"}, {"code": "0", "label": "Female"}]


class TestEnumerationShapes(unittest.TestCase):
    def test_reads_backend_dto_object_arrays(self):
        self.assertEqual(enumeration_labels(DTO_ENUMS), ["Male", "Female"])
        self.assertEqual(enumeration_codes(DTO_ENUMS), ["1", "0"])

    def test_resolves_dto_labels_and_codes(self):
        self.assertEqual(enumeration_code_for_label(DTO_ENUMS, "Male"), "1")
        self.assertEqual(enumeration_code_for_label(DTO_ENUMS, "male"), "1")
        self.assertEqual(enumeration_code_for_label(DTO_ENUMS, "0"), "0")
        self.assertIsNone(enumeration_code_for_label(DTO_ENUMS, "Unknown"))

    def test_keeps_mapping_and_scalar_list_shapes(self):
        mapping = {"M": "Male", "F": "Female"}
        self.assertEqual(enumeration_labels(mapping), ["Male", "Female"])
        self.assertEqual(enumeration_codes(mapping), ["M", "F"])
        self.assertEqual(enumeration_code_for_label(mapping, "Male"), "M")
        self.assertEqual(enumeration_labels(["M", "F"]), ["M", "F"])
        self.assertEqual(enumeration_codes(["M", "F"]), ["M", "F"])
        self.assertEqual(enumeration_code_for_label(["M", "F"], "F"), "F")

    def test_resolve_level_code_maps_labels_and_keeps_explicit_codes(self):
        variable = Variable({"code": "sex", "type": "nominal", "enumerations": DTO_ENUMS})
        self.assertEqual(resolve_level_code(variable, "Male"), "1")
        self.assertEqual(resolve_level_code(variable, "0"), "0")
        self.assertEqual(resolve_level_code(variable, "Unknown"), "Unknown")
        self.assertEqual(resolve_level_code(None, "AD"), "AD")
        self.assertIsNone(resolve_level_code(variable, None))

    def test_exact_codes_win_over_labels_that_look_like_codes(self):
        # A level named like another entry's code must not shadow the exact code.
        self.assertEqual(
            enumeration_code_for_label([{"code": "1", "label": "2"}, {"code": "2", "label": "3"}], "2"),
            "2",
        )
        self.assertEqual(enumeration_code_for_label({"1": "2", "2": "3"}, "2"), "2")
        # The legacy shapes keep resolving their falsy and integer levels.
        self.assertEqual(enumeration_code_for_label([0, 1], 0), "0")
        self.assertEqual(enumeration_code_for_label({0: "No", 1: "Yes"}, 0), "0")

    def test_resolves_falsy_levels(self):
        # 0 and False must not collapse into an empty needle.
        self.assertEqual(enumeration_code_for_label(DTO_ENUMS, 0), "0")
        self.assertEqual(
            enumeration_code_for_label(
                [{"code": "0", "label": "False"}, {"code": "1", "label": "True"}], False
            ),
            "0",
        )

    def test_reads_json_number_codes_and_negative_codes(self):
        number_codes = [{"code": 0, "label": "Female"}, {"code": 1, "label": "Male"}]
        self.assertEqual(enumeration_codes(number_codes), ["0", "1"])
        self.assertEqual(enumeration_code_for_label(number_codes, 0), "0")
        variable = Variable({"code": "sex", "type": "binary", "enumerations": number_codes})
        self.assertTrue(variable.is_integer_coded())

        negative = [{"code": "-1", "label": "Neg"}, {"code": "2", "label": "Pos"}]
        self.assertEqual(enumeration_code_for_label(negative, "-1"), "-1")
        self.assertEqual(enumeration_code_for_label(negative, "Neg"), "-1")
        self.assertTrue(
            Variable({"code": "v", "type": "nominal", "enumerations": negative}).is_integer_coded()
        )

    def test_explicit_codes_are_never_case_folded_into_a_sibling_level(self):
        # Legacy text codes differing only in case: an exact code resolves to
        # itself even when a sibling code case-folds onto the same needle.
        entries = [
            {"code": "BL", "label": "Baseline"},
            {"code": "bl", "label": "Alternate baseline"},
        ]
        self.assertEqual(enumeration_code_for_label(entries, "bl"), "bl")
        self.assertEqual(enumeration_code_for_label(entries, "BL"), "BL")
        self.assertEqual(enumeration_code_for_label(entries, "Baseline"), "BL")
        self.assertEqual(
            enumeration_code_for_label({"BL": "Baseline", "bl": "Alternate baseline"}, "bl"),
            "bl",
        )

    def test_literal_codes_match_scalar_lists_and_padded_input(self):
        # Scalar lists keep the same literal-code precedence as DTO entries and
        # mappings, and padded explicit codes are not case-folded either.
        self.assertEqual(enumeration_code_for_label(["BL", "bl"], "bl"), "bl")
        self.assertEqual(enumeration_code_for_label(["BL", "bl"], "BL"), "BL")
        entries = [{"code": "BL", "label": "Baseline"}, {"code": "bl", "label": "Alt"}]
        self.assertEqual(enumeration_code_for_label(entries, " bl "), "bl")
        self.assertEqual(
            enumeration_code_for_label({"BL": "Baseline", "bl": "Alt"}, " bl "),
            "bl",
        )

    def test_exact_padded_declared_codes_win_over_trimmed_siblings(self):
        # The original input is checked against the raw declared codes first:
        # an exact padded code must not lose to a trimmed or case-folded
        # sibling level.
        self.assertEqual(
            enumeration_code_for_label({"BL": "Baseline", " bl ": "Alternate"}, " bl "),
            " bl ",
        )
        self.assertEqual(enumeration_code_for_label(["BL", " bl "], " bl "), " bl ")
        # Round-3 behavior is preserved: case-exact codes win over case-folded
        # siblings, and padded explicit codes match stripped declared codes.
        self.assertEqual(enumeration_code_for_label(["BL", "bl"], "bl"), "bl")
        entries = [{"code": "BL", "label": "Baseline"}, {"code": "bl", "label": "Alt"}]
        self.assertEqual(enumeration_code_for_label(entries, " bl "), "bl")

    def test_raw_declared_codes_win_and_serialize_verbatim(self):
        # Exaflow binds filter strings verbatim, so a padded declared code is
        # matched and serialized as declared; a trimmed input must not
        # re-select a padded sibling declared before the exact code.
        dto = [{"code": " bl ", "label": "A"}, {"code": "bl", "label": "B"}]
        self.assertEqual(enumeration_code_for_label(dto, " bl "), " bl ")
        self.assertEqual(enumeration_code_for_label(dto, "bl"), "bl")
        padded_first = {" bl ": "Alternate", "bl": "Plain"}
        self.assertEqual(enumeration_code_for_label(padded_first, "\tbl\t"), "bl")
        self.assertEqual(enumeration_code_for_label(padded_first, " bl "), " bl ")
        self.assertEqual(enumeration_code_for_label([" bl ", "bl"], "\tbl\t"), "bl")
        self.assertEqual(enumeration_code_for_label([" bl ", "bl"], " bl "), " bl ")

    def test_numeric_input_prefers_a_bare_declared_code(self):
        # A bare numeric input is compared in its string form in the exact
        # pass, so a padded sibling declared before the bare code does not win.
        self.assertEqual(enumeration_code_for_label({" 1 ": "Padded", "1": "Plain"}, 1), "1")
        self.assertEqual(enumeration_code_for_label([" 1 ", "1"], 1), "1")
        # A single padded declared code still resolves through the fallback.
        self.assertEqual(enumeration_code_for_label({" 1 ": "Padded"}, 1), " 1 ")

    def test_resolve_level_code_passes_through_variables_without_enumerations(self):
        from mip.derived import DerivedVariable

        derived = DerivedVariable(label="Created")
        self.assertEqual(resolve_level_code(derived, "AD"), "AD")


class TestIntegerCoded(unittest.TestCase):
    def test_variable_integer_coded_mirrors_exaflow(self):
        coded = Variable({"code": "sex", "type": "nominal", "enumerations": DTO_ENUMS})
        self.assertTrue(coded.is_integer_coded())

        legacy = Variable(
            {"code": "visitid", "type": "nominal", "enumerations": [{"code": "BL", "label": "Baseline"}]}
        )
        self.assertFalse(legacy.is_integer_coded())

        continuous = Variable({"code": "age", "type": "continuous", "enumerations": [{"code": "1", "label": "x"}]})
        self.assertFalse(continuous.is_integer_coded())

        leading_zero = Variable({"code": "v", "type": "nominal", "enumerations": [{"code": "07", "label": "x"}]})
        self.assertFalse(leading_zero.is_integer_coded())

        without_enumerations = Variable({"code": "free", "type": "nominal"})
        self.assertFalse(without_enumerations.is_integer_coded())


if __name__ == "__main__":
    unittest.main()