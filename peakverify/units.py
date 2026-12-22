"""Small, explicit unit grammar. No expression execution or external registry."""
from dataclasses import dataclass
from decimal import Decimal, localcontext
import re
from fractions import Fraction

# Base order follows the tuple below. Integer powers only.
BASE = ("kg", "m", "s", "A", "K", "mol", "cd")
ZERO = (0,) * len(BASE)


@dataclass(frozen=True)
class Unit:
    scale: Fraction
    dims: tuple[int, ...]


UNITS = {name: Unit(Fraction(1), tuple(int(j == i) for j in range(7)))
         for i, name in enumerate(BASE)}
UNITS["1"] = Unit(Fraction(1), ZERO)
UNITS["sr"] = UNITS["1"]
TOKEN = re.compile(r"([A-Za-zµ]+|1)(?:\^([+-]?[0-9]{1,2}))?")


def parse(spec: str) -> Unit:
    """Read products and quotients left to right, e.g. kg*m/s^2."""
    if not isinstance(spec, str) or not 1 <= len(spec) <= 160:
        raise ValueError("expected a unit expression of 1–160 characters")
    parts = re.split(r"([*/])", spec.strip())
    dims = list(ZERO)
    scale = Fraction(1)
    sign = 1
    for part in parts:
        if part in ("*", "/"):
            sign = 1 if part == "*" else -1
            continue
        token = TOKEN.fullmatch(part.strip())
        if not token or token[1] not in UNITS:
            raise ValueError(f"unknown or malformed unit: {part!r}")
        base = UNITS[token[1]]
        power = sign * int(token[2] or "1")
        if abs(power) > 12:
            raise ValueError("unit exponent out of range [-12,12]")
        scale *= base.scale ** power
        dims = [d + power * b for d, b in zip(dims, base.dims)]
    return Unit(scale, tuple(dims))


for name, expression in [
    ("Hz", "1/s"), ("N", "kg*m/s^2"), ("Pa", "N/m^2"), ("J", "N*m"),
    ("W", "J/s"), ("C", "A*s"), ("V", "W/A"), ("Ohm", "V/A"),
    ("F", "C/V"), ("Wb", "V*s"), ("T", "Wb/m^2"), ("H", "Wb/A"),
    ("L", "m^3"), ("g", "kg")
]:
    UNITS[name] = parse(expression)
for name in ("L", "g"):
    UNITS[name] = Unit(Fraction(1, 1000), UNITS[name].dims)
for name, factor in (("min", 60), ("h", 3600)):
    UNITS[name] = Unit(Fraction(factor), UNITS["s"].dims)
for prefix, exponent in {"n": -9, "u": -6, "µ": -6, "m": -3, "c": -2,
                         "k": 3, "M": 6, "G": 9}.items():
    for name in "m g s A mol Hz N Pa J W C V Ohm F Wb T H L".split():
        base = UNITS[name]
        UNITS[prefix + name] = Unit(base.scale * Fraction(10) ** exponent, base.dims)


def compatible(left: str, right: str) -> bool:
    """Compare dimensions, irrespective of scale."""
    return parse(left).dims == parse(right).dims


def convert(value, source: str, target: str) -> Decimal:
    """Return a decimal value rounded to 34 significant digits."""
    a, b = parse(source), parse(target)
    if a.dims != b.dims:
        raise ValueError(f"incompatible dimensions: {source} and {target}")
    number = Decimal(str(value))
    if not number.is_finite() or abs(number.adjusted()) > 10000:
        raise ValueError("non-finite or out-of-range input")
    with localcontext() as ctx:
        ctx.prec = 34
        factor = Fraction(number) * a.scale / b.scale
        return Decimal(factor.numerator) / Decimal(factor.denominator)
