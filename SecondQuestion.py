from __future__ import annotations

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable, Optional, Union

NumberLike = Union[Decimal, int, float, str]


def _to_decimal(value: NumberLike, field_name: str) -> Decimal:
    """Safely convert numeric input to a finite Decimal, rejecting booleans."""
    if isinstance(value, bool):
        raise TypeError(f"{field_name} must be a number, not bool.")
    try:
        dec = Decimal(str(value)) if isinstance(value, float) else Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise TypeError(f"{field_name} must be a valid number.") from exc

    if not dec.is_finite():
        raise ValueError(f"{field_name} must be a finite number.")
    return dec


def apply_discount(
    price: NumberLike,
    discount_percent: NumberLike = 0,
    applied: Optional[Iterable[NumberLike]] = None,
) -> tuple[Decimal, list[Decimal]]:
    """Validate inputs, apply a percentage discount, and return (final_price, applied_discounts)."""
    price_dec = _to_decimal(price, "price")
    discount_dec = _to_decimal(discount_percent, "discount_percent")

    if price_dec < 0:
        raise ValueError("price cannot be negative.")
    if not (Decimal("0") <= discount_dec <= Decimal("100")):
        raise ValueError("discount_percent must be between 0 and 100.")

    # Guard against strings/bytes being treated as iterables and validate history items
    if applied is None:
        applied_history: list[Decimal] = []
    elif isinstance(applied, (str, bytes)):
        raise TypeError("applied must be an iterable of numbers, not str/bytes.")
    else:
        applied_history = [_to_decimal(d, "applied item") for d in applied]

    discount_amount = price_dec * (discount_dec / Decimal("100"))
    try:
        final_price = (price_dec - discount_amount).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
    except InvalidOperation as exc:
        raise ValueError("price is too large to quantize to 2 decimal places.") from exc

    if discount_dec > 0:
        applied_history.append(discount_dec)

    return final_price, applied_history



    """
    Problems found in the original code

    1. Mutable default argument (applied=[])

    Problem: The default list is created once and shared by every call that omits applied.
    Impact: Discounts leak between unrelated orders, the list grows forever, and the tracked discount history depends on prior calls.
    Fix: Default is None, and a fresh list is built on each call.

    2. No validation of price or discount_percent

    Problem: Neither input is checked for type or range.
    Impact: A discount over 100% gives a negative total, a negative discount becomes a surcharge, and a negative price gives a negative total. None and bad strings crash with confusing errors, booleans act as 1/0, and nan/inf silently corrupt billing.
    Fix: _to_decimal rejects non-numbers, booleans and non-finite values, and range checks enforce price >= 0 and discount between 0 and 100.

    3. Float math and round() for money

    Problem: Binary floats can't represent many decimals exactly, and round(2.675, 2) gives 2.67, not 2.68.
    Impact: Penny errors pile up across orders and break reconciliation.
    Fix: Decimal with explicit ROUND_HALF_UP, with floats converted through str() first.

    4. Hidden, undocumented side effect on a caller-supplied list

    Problem: When a caller passes their own list, the function silently mutates it.
    Impact: Hard-to-trace state bugs for callers.
    Fix: It builds a new list and returns it instead of mutating the original.

    5. Noisy audit trail

    Problem: A 0% discount was recorded even though nothing was applied.
    Impact: The discount history fills up with meaningless entries.
    Fix: A discount is only appended when it is greater than 0.

    Extra hardening in my corrected version

    6. Validating the applied input

    Risk: A string would be iterated character by character, and non-numeric items could enter the history.
    Fix: str/bytes are rejected, and every item goes through _to_decimal.

    7. Huge prices and quantize

    Risk: Once Decimal is used, prices beyond its 28-digit precision raise a raw InvalidOperation.
    Fix: It is caught and re-raised as a clear ValueError.

    Design notes

    Validation runs before any state is built, so a failed call changes nothing.
    The return type is now (final_price, applied_history), so callers need to unpack the tuple.
    No external libraries are needed, only the built-in decimal and typing modules. Thanks to Union and from __future__ import annotations, it runs on Python 3.7+.
    """