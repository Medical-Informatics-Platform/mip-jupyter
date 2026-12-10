"""Filter expression DSL for backend-compatible payloads."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from decimal import Decimal
from decimal import InvalidOperation
from math import isfinite
from typing import Any

from .exceptions import UnsupportedOperationError
from .labels import internal_code

# Int conversion stays inside the 64-bit range: exaflow binds filter values to
# integer columns, and a huge declared code must not expand into a giant
# integer (Python raises past its integer-string digit limit).
_BACKEND_INT_MAX = Decimal(2**63 - 1)
_BACKEND_INT_MIN = Decimal(-(2**63))

_OPERATOR_MAP = {
    "==": "equal",
    "!=": "not_equal",
    ">": "greater",
    ">=": "greater_or_equal",
    "<": "less",
    "<=": "less_or_equal",
    "in": "in",
    "not_in": "not_in",
    "is_null": "is_null",
    "is_not_null": "is_not_null",
    "between": "between",
    "not_between": "not_between",
    "contains": "contains",
    "starts_with": "starts_with",
    "ends_with": "ends_with",
}

_NEGATED_OPERATORS = {
    "equal": "not_equal",
    "not_equal": "equal",
    "less": "greater_or_equal",
    "greater": "less_or_equal",
    "less_or_equal": "greater",
    "greater_or_equal": "less",
    "in": "not_in",
    "not_in": "in",
    "is_null": "is_not_null",
    "is_not_null": "is_null",
    "between": "not_between",
    "not_between": "between",
}


@dataclass(frozen=True)
class FilterExpression:
    """Serializable filter expression."""

    payload: dict[str, Any]

    def explain(
        self,
        *,
        lookup: dict[str, str] | None = None,
        enum_lookups: dict[str, dict[str, str]] | None = None,
    ) -> dict[str, Any]:
        payload = _copy_payload(self.payload)
        if lookup is None:
            return payload
        from .labels import sanitize_filter_payload

        return sanitize_filter_payload(payload, lookup, enum_lookups=enum_lookups)

    def to_payload(self) -> dict[str, Any]:
        return _copy_payload(self.payload)

    def __and__(self, other: "FilterExpression") -> "FilterExpression":
        return _combine("AND", self, other)

    def __or__(self, other: "FilterExpression") -> "FilterExpression":
        return _combine("OR", self, other)

    def __invert__(self) -> "FilterExpression":
        return FilterExpression(_negate_payload(self.payload))


def _negate_payload(payload: dict[str, Any]) -> dict[str, Any]:
    copied = _copy_payload(payload)
    if "condition" in copied:
        condition = copied["condition"]
        rules = copied["rules"]
        if condition == "AND":
            return {"condition": "OR", "rules": [_negate_payload(rule) for rule in rules]}
        if condition == "OR":
            return {"condition": "AND", "rules": [_negate_payload(rule) for rule in rules]}
        raise UnsupportedOperationError(f"Filter negation is not supported for condition {condition!r}.")
    operator = copied.get("operator")
    negated = _NEGATED_OPERATORS.get(operator)
    if negated is None:
        raise UnsupportedOperationError(f"Filter negation is not supported for operator {operator!r}.")
    copied["operator"] = negated
    return copied


def _copy_payload(payload: dict[str, Any]) -> dict[str, Any]:
    copied = deepcopy(payload)
    if "rules" in copied:
        copied["rules"] = [dict(item) if isinstance(item, dict) else item for item in copied["rules"]]
    return copied


def _combine(condition: str, left: FilterExpression, right: FilterExpression) -> FilterExpression:
    return FilterExpression({"condition": condition, "rules": [left.to_payload(), right.to_payload()]})


class F:
    """Bound variable used to create filter expressions."""

    def __init__(self, variable: Any):
        self._variable = variable
        self.field = internal_code(variable)

    def __eq__(self, value: Any) -> FilterExpression:  # type: ignore[override]
        return self._rule("==", value)

    def __ne__(self, value: Any) -> FilterExpression:  # type: ignore[override]
        return self._rule("!=", value)

    def __gt__(self, value: Any) -> FilterExpression:
        return self._rule(">", value)

    def __ge__(self, value: Any) -> FilterExpression:
        return self._rule(">=", value)

    def __lt__(self, value: Any) -> FilterExpression:
        return self._rule("<", value)

    def __le__(self, value: Any) -> FilterExpression:
        return self._rule("<=", value)

    def isin(self, values: Any) -> FilterExpression:
        return self._rule("in", list(values))

    def not_in(self, values: Any) -> FilterExpression:
        return self._rule("not_in", list(values))

    def is_null(self) -> FilterExpression:
        return self._rule("is_null", None)

    def is_not_null(self) -> FilterExpression:
        return self._rule("is_not_null", None)

    def between(self, lower: Any, upper: Any) -> FilterExpression:
        return self._rule("between", [lower, upper])

    def not_between(self, lower: Any, upper: Any) -> FilterExpression:
        return self._rule("not_between", [lower, upper])

    def contains(self, value: Any) -> FilterExpression:
        return self._rule("contains", value)

    def starts_with(self, value: Any) -> FilterExpression:
        return self._rule("starts_with", value)

    def ends_with(self, value: Any) -> FilterExpression:
        return self._rule("ends_with", value)

    def _rule(self, operator: str, value: Any) -> FilterExpression:
        serialized = self._serialize_value(value)
        return FilterExpression(
            {
                "id": self.field,
                "field": self.field,
                "operator": _OPERATOR_MAP.get(operator, operator),
                "value": serialized,
                "type": _value_type(serialized),
            }
        )

    def _serialize_value(self, value: Any) -> Any:
        if isinstance(value, (list, tuple)):
            return [self._serialize_scalar(item) for item in value]
        return self._serialize_scalar(value)

    def _serialize_scalar(self, value: Any) -> Any:
        if isinstance(value, bool):
            # Exaflow type-checks categorical filter values against int/str and
            # rejects booleans; keep them so validation still rejects them rather
            # than silently reinterpreting True as a level code.
            return value
        if value is None:
            # Exaflow's null operators only accept JSON null; a null check must
            # never resolve through an enumeration (a blank declared code would
            # otherwise turn it into an empty-string value).
            return None
        if hasattr(self._variable, "enumeration_code_for"):
            mapped = self._variable.enumeration_code_for(value)
            if mapped is not None:
                return self._as_backend_level(mapped)
        return value

    def _as_backend_level(self, code_text: str) -> Any:
        """Exaflow type-checks a rule value against the column: integer-coded
        categorical columns (visitid included) and numerical columns (discrete,
        continuous) take JSON numbers; text-coded columns take strings.
        Exaflow's FLOAT accepts ints, so integer conversion is tried first."""
        if hasattr(self._variable, "is_integer_coded") and self._variable.is_integer_coded():
            try:
                return int(code_text)
            except (TypeError, ValueError):
                return code_text
        if hasattr(self._variable, "is_numerical") and self._variable.is_numerical():
            try:
                return int(code_text)
            except (TypeError, ValueError):
                pass
            try:
                number = float(code_text)
            except (TypeError, ValueError):
                return code_text
            if not isfinite(number):
                # "inf"/"nan" codes are not filter values; send the declared
                # text so exaflow rejects it loudly instead of emitting a
                # non-JSON number.
                return code_text
            variable_type = getattr(self._variable, "_type", None)
            if callable(variable_type) and variable_type() == "discrete":
                integral = _integral_code_value(code_text)
                if integral is not None and _BACKEND_INT_MIN <= integral <= _BACKEND_INT_MAX:
                    # Discrete columns are INTEGER in exaflow, so an integral
                    # code declared as "1.0" must go out as a JSON integer
                    # within the supported range. Fractional or out-of-range
                    # codes stay numbers and are rejected loudly (never
                    # rounded, never expanded into huge integers).
                    return int(integral)
            return number
        return code_text


def _integral_code_value(code_text: str) -> Decimal | None:
    """The finite Decimal of a code text when it represents an exact integer,
    else None. Integrality is judged from the original text: float conversion
    can mask a fractional code (`float("1.0000000000000001") == 1.0`), which
    would slip a wrong integer past exaflow's integer-column check."""
    try:
        value = Decimal(code_text)
        if value.is_finite() and value == value.to_integral_value():
            return value
    except (InvalidOperation, OverflowError, ValueError):
        pass
    return None


def _value_type(value: Any) -> str:
    if isinstance(value, (list, tuple)):
        for item in value:
            if item is not None:
                return _value_type(item)
        return "string"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int) and not isinstance(value, bool):
        return "integer"
    if isinstance(value, float):
        return "double"
    return "string"
