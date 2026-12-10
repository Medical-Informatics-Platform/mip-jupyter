import unittest
from types import SimpleNamespace

from mip.filters import F


class TestFilters(unittest.TestCase):
    def test_operator_serializes_variable_code(self):
        age = SimpleNamespace(_code="age", label="Age")
        payload = (F(age) >= 50).explain()
        self.assertEqual(payload["field"], "age")
        self.assertEqual(payload["operator"], "greater_or_equal")
        self.assertEqual(payload["value"], 50)

    def test_methods_and_composition(self):
        expr = (F("mmse").is_not_null() & F("sex").isin(["M", "F"])) | ~F("diagnosis").isin(["AD"])
        payload = expr.explain()
        self.assertEqual(payload["condition"], "OR")
        self.assertEqual(payload["rules"][0]["condition"], "AND")
        self.assertEqual(payload["rules"][1]["operator"], "not_in")
        self.assertEqual(payload["rules"][1]["value"], ["AD"])

    def test_between_and_to_payload(self):
        age = SimpleNamespace(_code="age", label="Age")
        expr = F(age).between(20, 26)
        payload = expr.to_payload()
        self.assertEqual(payload["operator"], "between")
        self.assertEqual(payload["value"], [20, 26])

    def test_isin_accepts_enumeration_labels(self):
        sex = SimpleNamespace(
            _code="sex",
            label="Sex",
            _data={"enumerations": {"M": "Male", "F": "Female"}},
        )

        def enumeration_code_for(value):
            from mip.labels import enumeration_code_for_label

            return enumeration_code_for_label(sex._data["enumerations"], value)

        sex.enumeration_code_for = enumeration_code_for
        payload = F(sex).isin(["Male", "Female"]).to_payload()
        self.assertEqual(payload["value"], ["M", "F"])

    def test_integer_coded_levels_serialize_as_json_integers(self):
        from mip.variables import Variable

        visitid = Variable(
            {
                "code": "visitid",
                "label": "Visit",
                "type": "nominal",
                "enumerations": [{"code": "1", "label": "Baseline"}, {"code": "2", "label": "Follow-up"}],
            }
        )
        payload = F(visitid).isin(["Baseline", "2"]).to_payload()
        self.assertEqual(payload["value"], [1, 2])
        self.assertEqual(payload["type"], "integer")

    def test_text_coded_levels_and_discrete_values_keep_their_shape(self):
        from mip.variables import Variable

        visitid = Variable(
            {
                "code": "visitid",
                "label": "Visit",
                "type": "nominal",
                "enumerations": [{"code": "BL", "label": "Baseline"}],
            }
        )
        payload = (F(visitid) == "Baseline").to_payload()
        self.assertEqual(payload["value"], "BL")
        self.assertEqual(payload["type"], "string")

        age = Variable({"code": "age", "label": "Age", "type": "discrete"})
        payload = (F(age) >= 50).to_payload()
        self.assertEqual(payload["value"], 50)
        self.assertEqual(payload["type"], "integer")

    def test_booleans_pass_through_so_exaflow_validation_rejects_them(self):
        from mip.variables import Variable

        flag = Variable(
            {
                "code": "flag",
                "label": "Flag",
                "type": "binary",
                "enumerations": [{"code": "0", "label": "False"}, {"code": "1", "label": "True"}],
            }
        )
        # Exaflow type-checks categorical filter values against int/str and rejects
        # booleans; the client keeps them so validation still rejects them instead
        # of silently reinterpreting True as the level 1.
        payload = (F(flag) == True).to_payload()
        self.assertIs(payload["value"], True)
        self.assertEqual(payload["type"], "boolean")
        payload = (F(flag) == False).to_payload()
        self.assertIs(payload["value"], False)
        self.assertEqual(payload["type"], "boolean")

    def test_falsy_integer_levels_resolve_to_codes(self):
        from mip.variables import Variable

        sex = Variable(
            {
                "code": "sex",
                "label": "Sex",
                "type": "binary",
                "enumerations": [{"code": "0", "label": "Female"}, {"code": "1", "label": "Male"}],
            }
        )
        payload = (F(sex) == 0).to_payload()
        self.assertEqual(payload["value"], 0)
        self.assertEqual(payload["type"], "integer")

        mixed = Variable(
            {
                "code": "mix",
                "label": "Mix",
                "type": "nominal",
                "enumerations": [{"code": "0", "label": "Zero"}, {"code": "X", "label": "Ex"}],
            }
        )
        payload = (F(mixed) == 0).to_payload()
        self.assertEqual(payload["value"], "0")
        self.assertEqual(payload["type"], "string")

    def test_discrete_levels_serialize_as_json_numbers(self):
        from mip.variables import Variable

        score = Variable(
            {
                "code": "score",
                "label": "Score",
                "type": "discrete",
                "enumerations": [{"code": "0", "label": "Zero"}],
            }
        )
        # Exaflow stores discrete columns as integers (only continuous is FLOAT),
        # so a resolved level must go out as a JSON number, not its code string.
        payload = (F(score) == 0).to_payload()
        self.assertEqual(payload["value"], 0)
        self.assertEqual(payload["type"], "integer")

        rate = Variable(
            {
                "code": "rate",
                "label": "Rate",
                "type": "continuous",
                "enumerations": [{"code": "1", "label": "One"}],
            }
        )
        payload = (F(rate) == 1).to_payload()
        self.assertEqual(payload["value"], 1)
        self.assertEqual(payload["type"], "integer")

    def test_case_variant_codes_keep_their_declared_case(self):
        from mip.variables import Variable

        visitid = Variable(
            {
                "code": "visitid",
                "label": "Visit",
                "type": "nominal",
                "enumerations": [
                    {"code": "BL", "label": "Baseline"},
                    {"code": "bl", "label": "Alternate baseline"},
                ],
            }
        )
        # An explicit code that differs from a sibling only in case must resolve
        # to itself; case-folding it into "BL" would silently filter the wrong level.
        payload = (F(visitid) == "bl").to_payload()
        self.assertEqual(payload["value"], "bl")
        self.assertEqual(payload["type"], "string")

    def test_discrete_levels_stay_integers_when_the_code_is_integral(self):
        from mip.variables import Variable

        score = Variable(
            {
                "code": "score",
                "label": "Score",
                "type": "discrete",
                "enumerations": [{"code": "1.0", "label": "One"}],
            }
        )
        # Exaflow stores discrete columns as INTEGER, so an integral code
        # declared as "1.0" must go out as a JSON integer, not a double.
        payload = (F(score) == "One").to_payload()
        self.assertEqual(payload["value"], 1)
        self.assertEqual(payload["type"], "integer")

        rate = Variable(
            {
                "code": "rate",
                "label": "Rate",
                "type": "continuous",
                "enumerations": [{"code": "0.5", "label": "Half"}],
            }
        )
        # Continuous keeps the float fallback; exaflow's FLOAT accepts it.
        payload = (F(rate) == "Half").to_payload()
        self.assertEqual(payload["value"], 0.5)
        self.assertEqual(payload["type"], "double")

        fraction = Variable(
            {
                "code": "fraction",
                "label": "Fraction",
                "type": "discrete",
                "enumerations": [{"code": "1.5", "label": "OneAndHalf"}],
            }
        )
        # A fractional discrete code is never rounded to an integer.
        payload = (F(fraction) == "OneAndHalf").to_payload()
        self.assertEqual(payload["value"], 1.5)
        self.assertEqual(payload["type"], "double")

        almost_one = Variable(
            {
                "code": "almost",
                "label": "Almost",
                "type": "discrete",
                "enumerations": [{"code": "1.0000000000000001", "label": "AlmostOne"}],
            }
        )
        # Integrality is judged from the original code text: float conversion
        # masks the fraction (float("1.0000000000000001") == 1.0), which would
        # slip a wrong integer past exaflow's integer-column check.
        payload = (F(almost_one) == "AlmostOne").to_payload()
        self.assertEqual(payload["value"], 1.0)
        self.assertEqual(payload["type"], "double")

    def test_padded_declared_codes_reach_the_wire_unchanged(self):
        from mip.variables import Variable

        variable = Variable(
            {
                "code": "visit",
                "label": "Visit",
                "type": "nominal",
                "enumerations": {"BL": "Baseline", " bl ": "Alternate"},
            }
        )
        # The exact declared code " bl " must win over the case-folded "BL"
        # sibling, so the wire keeps the level the user named.
        payload = (F(variable) == " bl ").to_payload()
        self.assertEqual(payload["value"], " bl ")
        self.assertEqual(payload["type"], "string")

    def test_padded_dto_codes_reach_the_wire_as_declared(self):
        from mip.variables import Variable

        variable = Variable(
            {
                "code": "visit",
                "label": "Visit",
                "type": "nominal",
                "enumerations": [
                    {"code": " bl ", "label": "Alternate"},
                    {"code": "bl", "label": "Plain"},
                ],
            }
        )
        # The backend forwards the DTO codes as supplied and exaflow binds
        # filter strings verbatim, so the exact padded code must reach the
        # wire as declared instead of the trimmed sibling.
        payload = (F(variable) == " bl ").to_payload()
        self.assertEqual(payload["value"], " bl ")
        self.assertEqual(payload["type"], "string")

    def test_out_of_range_discrete_codes_never_expand_into_huge_integers(self):
        from mip.variables import Variable

        huge = Variable(
            {
                "code": "score",
                "label": "Score",
                "type": "discrete",
                "enumerations": [{"code": "1e5000", "label": "Huge"}],
            }
        )
        # int(Decimal("1e5000")) exceeds Python's integer-string digit limit;
        # the declared text goes out instead so exaflow rejects it loudly
        # against the INTEGER column.
        payload = (F(huge) == "Huge").to_payload()
        self.assertEqual(payload["value"], "1e5000")
        self.assertEqual(payload["type"], "string")

        far = Variable(
            {
                "code": "far",
                "label": "Far",
                "type": "discrete",
                "enumerations": [{"code": "1e100", "label": "Far away"}],
            }
        )
        # Finite but out of the supported integer range: the double goes out
        # (never an expanded integer — that would fail the value assertion
        # against the boundless mutant) and exaflow rejects it against the
        # INTEGER column.
        payload = (F(far) == "Far away").to_payload()
        self.assertEqual(payload["value"], 1e100)
        self.assertEqual(payload["type"], "double")

    def test_null_checks_never_resolve_through_enumerations(self):
        from mip.variables import Variable

        score = Variable(
            {
                "code": "score",
                "label": "Score",
                "type": "discrete",
                "enumerations": [{"code": "", "label": "None"}],
            }
        )
        # Exaflow's null operators only accept JSON null; a blank declared
        # code must not turn the check into an empty-string value.
        payload = F(score).is_null().to_payload()
        self.assertIsNone(payload["value"])
        payload = F(score).is_not_null().to_payload()
        self.assertIsNone(payload["value"])


if __name__ == "__main__":
    unittest.main()
