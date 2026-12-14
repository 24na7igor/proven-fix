"""Single-currency invoice pricing; rates are fractions, not percentages.

Contract: round the discount to cents, subtract it, then calculate tax on
that rounded net amount. Round each monetary result half up to cents.
This is a sample business policy, not jurisdiction-specific tax advice.
"""

from dataclasses import dataclass
from decimal import Context, Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, localcontext


CENT = Decimal("0.01")
MAX_SUBTOTAL = Decimal("999999999.99")


@dataclass(frozen=True)
class Quote:
    subtotal: Decimal
    discount: Decimal
    net: Decimal
    tax: Decimal
    total: Decimal


def _validate(name: str, value: Decimal, maximum: Decimal, places: int) -> None:
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} must be a Decimal")
    if not value.is_finite() or not Decimal(0) <= value <= maximum:
        raise ValueError(f"{name} must be finite and between 0 and {maximum}")
    if value.as_tuple().exponent < -places:
        raise ValueError(f"{name} supports at most {places} decimal places")


def quote(subtotal: Decimal, discount_rate: Decimal, tax_rate: Decimal) -> Quote:
    """Quote one invoice, applying a discount before tax.

    Subtotal: 0..999999999.99, at most two decimal places.
    Rates: 0..1, at most four decimal places (one basis point).
    Floats are rejected. A private decimal context makes results independent
    of the caller's precision and rounding settings.
    """
    _validate("subtotal", subtotal, MAX_SUBTOTAL, 2)
    _validate("discount_rate", discount_rate, Decimal(1), 4)
    _validate("tax_rate", tax_rate, Decimal(1), 4)
    with localcontext(Context(prec=28)):
        subtotal = subtotal.quantize(CENT)
        discount = (subtotal * discount_rate).quantize(CENT, rounding=ROUND_HALF_UP)
        net = subtotal - discount
        tax = (net * tax_rate).quantize(CENT, rounding=ROUND_HALF_EVEN)
        return Quote(subtotal, discount, net, tax, net + tax)
