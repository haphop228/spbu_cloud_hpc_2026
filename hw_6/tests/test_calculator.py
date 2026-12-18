from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.calculator import Calculation, display


@pytest.mark.parametrize(
    "a,op,b,expected",
    [
        ("0.10", "add", "0.2", "0.3"),
        ("-1.5", "sub", "3", "-4.5"),
        ("2", "mul", "10", "20"),
        ("-0", "mul", "3", "0"),
        ("1", "div", "8", "0.125"),
        ("1", "div", "3", "0." + "3" * 40),
        ("0.00000001", "mul", "0.00000001", "0.0000000000000001"),
    ],
)
def test_math(a, op, b, expected):
    assert display(Calculation(a=a, op=op, b=b).calculate()) == expected


@pytest.mark.parametrize(
    "value", ["3.000000001", "1234567890123", None, True, "1e55", "NaN", ""]
)
def test_invalid_operand(value):
    with pytest.raises(ValidationError):
        Calculation(a=value, op="add", b=2)


def test_large_product():
    n = "999999999999.99999999"
    assert Calculation(a=n, b=n, op="mul").calculate() == Decimal(
        "999999999999999999980000.0000000000000001"
    )
