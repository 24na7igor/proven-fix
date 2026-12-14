"""Behavioral tests for the invoice contract, using exact decimal inputs."""

import unittest
from decimal import Decimal, ROUND_DOWN, localcontext

from pricing import quote


D = Decimal


class QuoteTests(unittest.TestCase):
    def test_tax_half_cent_after_discount_rounds_up(self):
        # 30.00 - 10% = 27.00; 27.00 * 7.5% = 2.025, so tax is 2.03.
        result = quote(D("30.00"), D("0.10"), D("0.075"))
        self.assertEqual(result.net, D("27.00"))
        self.assertEqual(result.tax, D("2.03"))
        self.assertEqual(result.total, D("29.03"))

    def test_discount_then_tax(self):
        result = quote(D("100.00"), D("0.10"), D("0.075"))
        self.assertEqual(result.discount, D("10.00"))
        self.assertEqual(result.net, D("90.00"))
        self.assertEqual(result.tax, D("6.75"))
        self.assertEqual(result.total, D("96.75"))

    def test_no_discount(self):
        result = quote(D("19.99"), D("0"), D("0.05"))
        self.assertEqual(result.tax, D("1.00"))
        self.assertEqual(result.total, D("20.99"))

    def test_discount_is_rounded_before_tax(self):
        result = quote(D("1.05"), D("0.10"), D("1"))
        self.assertEqual(result.discount, D("0.11"))
        self.assertEqual(result.net, D("0.94"))
        self.assertEqual(result.tax, D("0.94"))
        self.assertEqual(result.total, D("1.88"))

    def test_tax_either_side_of_half_cent(self):
        for amount, expected in [("26.99", "2.02"), ("27.01", "2.03")]:
            with self.subTest(amount=amount):
                self.assertEqual(quote(D(amount), D("0"), D("0.075")).tax, D(expected))

    def test_zero_subtotal(self):
        self.assertEqual(quote(D("0"), D("0.10"), D("0.075")).total, D("0.00"))

    def test_full_discount(self):
        result = quote(D("30"), D("1"), D("0.075"))
        self.assertEqual(result.discount, D("30.00"))
        self.assertEqual(result.tax, D("0.00"))
        self.assertEqual(result.total, D("0.00"))

    def test_zero_tax(self):
        self.assertEqual(quote(D("30"), D("0.10"), D("0")).total, D("27.00"))

    def test_maximum_amount(self):
        self.assertEqual(quote(D("999999999.99"), D("0"), D("1")).total,
                         D("1999999999.98"))

    def test_caller_decimal_context_does_not_change_quote(self):
        with localcontext() as context:
            context.prec = 3
            context.rounding = ROUND_DOWN
            result = quote(D("100.00"), D("0.10"), D("0.075"))
        self.assertEqual(result.total, D("96.75"))

    def test_non_decimal_inputs_are_rejected(self):
        for index in range(3):
            args = [D("10"), D("0.10"), D("0.075")]
            args[index] = 0.1
            with self.subTest(index=index), self.assertRaises(TypeError):
                quote(*args)

    def test_out_of_contract_inputs_are_rejected(self):
        cases = [
            (0, "-0.01"), (0, "1000000000"), (0, "1.001"),
            (1, "-0.01"), (1, "1.01"), (1, "0.00001"),
            (2, "-0.01"), (2, "1.01"), (2, "0.00001"),
        ]
        cases += [(index, value) for index in range(3)
                  for value in ("NaN", "sNaN", "Infinity", "-Infinity")]
        for index, value in cases:
            args = [D("10"), D("0.10"), D("0.075")]
            args[index] = D(value)
            with self.subTest(index=index, value=value), self.assertRaises(ValueError):
                quote(*args)


if __name__ == "__main__":
    unittest.main()
