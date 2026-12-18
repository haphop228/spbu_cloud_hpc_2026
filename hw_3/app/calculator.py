"""Decimal arithmetic with an explicit precision for repeating fractions."""

import operator
import re
from decimal import Decimal, localcontext
from typing import Literal

from pydantic import BaseModel, ConfigDict, field_validator

OPERATIONS = {
    "add": operator.add,
    "sub": operator.sub,
    "mul": operator.mul,
    "div": operator.truediv,
}


class Calculation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    a: Decimal
    b: Decimal
    op: Literal["add", "sub", "mul", "div"]

    @field_validator("a", "b", mode="before")
    @classmethod
    def validate_operand(cls, value):
        if not re.fullmatch(r"-?\d{1,12}(?:\.\d{1,8})?", str(value), re.ASCII):
            raise ValueError("Введите до 12 цифр до точки и до 8 после неё.")
        return value

    def calculate(self) -> Decimal:
        if self.op == "div" and self.b == 0:
            raise ValueError("На ноль делить нельзя.")
        with localcontext() as ctx:
            ctx.prec = 40
            return OPERATIONS[self.op](self.a, self.b)


def display(number: Decimal) -> str:
    if number == 0:
        return "0"
    digits = format(number, "f")
    return digits.rstrip("0").rstrip(".") if "." in digits else digits
