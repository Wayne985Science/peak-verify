import unittest
from decimal import Decimal
from math import inf, nan, sqrt
from random import Random

from peakverify.constants import constant, DATASETS
from peakverify.units import parse, compatible, convert
from peakverify.numeric import compare, propagate, ratio


class Units(unittest.TestCase):
    def test_pressure(self):
        self.assertEqual(convert(1, "N/mm^2", "MPa"), 1)

    def test_time_factor_cancels_exactly(self):
        self.assertEqual(convert(72, "km/h", "m/s"), 20)

    def test_density(self):
        self.assertEqual(convert(1, "g/cm^3", "kg/m^3"), 1000)

    def test_volume(self):
        self.assertEqual(convert(1, "L", "cm^3"), 1000)

    def test_reciprocal(self):
        self.assertEqual(convert(1, "s^-1", "kHz"), Decimal(".001"))

    def test_dimension(self):
        self.assertTrue(compatible("kg*m^2/s^3", "V*A"))
        self.assertFalse(compatible("N*m", "N/m"))

    def test_micro(self):
        self.assertEqual(convert("1", "µm", "um"), 1)

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            convert(1, "N", "J")

    def test_reject_unsupported(self):
        for s in ["", "m s", "m**2", "m/", "kK", "°C", "m^13", "kg//s", "4", "1+1"]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                parse(s)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            convert("NaN", "s", "s")

    def test_random_roundtrip(self):
        rng = Random(3)
        for _ in range(250):
            x = Decimal(rng.randint(-10**9, 10**9)) / 100
            self.assertEqual(convert(convert(x, "Pa", "kPa"), "kPa", "Pa"), x)

    def test_si_dataset(self):
        self.assertEqual(len(DATASETS["SI-2019"]), 7)
        self.assertEqual(constant("c", unit="km/s")["value"], "299792.458")

    def test_iau_dataset(self):
        self.assertEqual(constant("au", edition="IAU-2012-B2", unit="km")["value"],
                         "149597870.7")
        with self.assertRaises(ValueError):
            constant("au", edition="SI-2019")

    def test_edition_guard(self):
        with self.assertRaises(ValueError):
            constant("c", edition="unlisted")


class Precision(unittest.TestCase):
    def test_threshold_inclusive(self):
        self.assertTrue(compare("1.005", "1", atol=".005", rtol=0)["passed"])

    def test_above_threshold(self):
        self.assertFalse(compare("1.00500001", "1", atol=".005", rtol=0)["passed"])

    def test_zero(self):
        self.assertIsNone(compare(0, 0)["relative"])
        self.assertFalse(compare("1e-200", 0)["passed"])

    def test_float_discrepancy(self):
        self.assertEqual(compare(0.1 + 0.2, "0.3")["absolute"], "4E-17")

    def test_negative_reference(self):
        self.assertTrue(compare(-11, -10, rtol="0.1")["passed"])

    def test_bad_tolerance(self):
        for x in [nan, inf, -1]:
            with self.assertRaises(ValueError):
                compare(1, 1, atol=x)

    def test_norm(self):
        self.assertEqual(propagate([1, -2], [3, 2]), 5)

    def test_norm_inputs(self):
        for a, b in [([], []), ([1], []), ([nan], [0]), ([2], [-1]), ([1e300], [1e300])]:
            with self.assertRaises(ValueError):
                propagate(a, b)

    def test_independent(self):
        self.assertAlmostEqual(ratio(1000, 100, 6, .8)["standard_uncertainty"], .1)

    def test_correlated(self):
        self.assertEqual(ratio(5, 5, 1, 1, 1)["standard_uncertainty"], 0)
        self.assertAlmostEqual(ratio(5, 5, 1, 1, -1)["standard_uncertainty"], .4)
        self.assertAlmostEqual(ratio(4, 2, .1, .2, .5)["standard_uncertainty"],
                               sqrt(.05**2 + .2**2 - .05*.2))

    def test_ratio_invalid(self):
        for a in [(1, 0, 1, 1), (1, 2, -1, 0), (1, 2, 1, 1, 1.1), (nan, 1, 2, 2)]:
            with self.assertRaises(ValueError):
                ratio(*a)

    def test_zero_numerator(self):
        self.assertEqual(ratio(0, 2, 1, .1)["standard_uncertainty"], .5)

    def test_linearization_warning(self):
        self.assertTrue(ratio(1, 2, 0, 1)["linearization_warning"])
