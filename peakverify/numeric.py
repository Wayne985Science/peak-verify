"""Reference-relative discrepancies and first-order uncertainty."""
import math
from fractions import Fraction
from decimal import Decimal, localcontext


def compare(observed, reference, *, atol="0", rtol="1e-9"):
    """Use |x-r| <= atol + rtol*|r|. A zero reference has no relative error."""
    x, r, a, b = map(lambda v: Decimal(str(v)), (observed, reference, atol, rtol))
    if not all(v.is_finite() and abs(v.adjusted()) <= 10000 for v in (x, r, a, b)):
        raise ValueError("finite inputs with moderate exponents required")
    if min(a, b) < 0:
        raise ValueError("tolerances must be nonnegative")
    with localcontext() as ctx:
        ctx.prec = 50
        error = abs(x - r)
        limit = a + b * abs(r)
        return dict(absolute=str(error), relative=str(error / abs(r)) if r else None,
                    limit=str(limit),
                    passed=abs(Fraction(x) - Fraction(r)) <=
                    Fraction(a) + Fraction(b) * abs(Fraction(r)))


def propagate(gradient, uncertainties):
    """Combined standard uncertainty for independent input quantities."""
    g, u = list(map(float, gradient)), list(map(float, uncertainties))
    if not g or len(g) != len(u) or not all(map(math.isfinite, g + u)) or min(u) < 0:
        raise ValueError("supply equal nonempty finite vectors and nonnegative uncertainties")
    result = math.hypot(*(x * y for x, y in zip(g, u)))
    if not math.isfinite(result):
        raise ValueError("uncertainty overflow")
    return result


def ratio(a, b, ua, ub, rho=0.0):
    """Ratio and first-order standard uncertainty, with optional correlation."""
    a, b, ua, ub, rho = map(float, (a, b, ua, ub, rho))
    if not all(map(math.isfinite, (a, b, ua, ub, rho))) or not b:
        raise ValueError("finite inputs and a nonzero denominator required")
    if min(ua, ub) < 0 or abs(rho) > 1:
        raise ValueError("require nonnegative uncertainties and |rho| <= 1")
    y = a / b
    if a != 0 and y == 0:
        raise ValueError("ratio underflow")
    p, q = ua / b, -y * (ub / b)
    if (ua and not p) or (ub and a and not q):
        raise ValueError("uncertainty contribution underflow")
    # Factor the correlation matrix to avoid subtracting nearly equal variances.
    u = math.hypot(p + rho * q, math.sqrt((1 - rho) * (1 + rho)) * q)
    if not math.isfinite(y) or not math.isfinite(u):
        raise ValueError("ratio or uncertainty exceeds binary64 range")
    return dict(value=y, standard_uncertainty=u, linearization_warning=abs(b) <= 3 * ub)
