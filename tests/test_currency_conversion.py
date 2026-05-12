import unittest
from unittest.mock import patch

import stockwatch


class CurrencyConversionTests(unittest.TestCase):
    def test_compute_totals_converts_usd_position_to_cad(self):
        positions = [{"symbol": "GOOG", "shares": 2}]
        quotes = {
            "GOOG": {
                "regularMarketPrice": 100,
                "regularMarketPreviousClose": 90,
                "currency": "USD",
            }
        }

        with patch.object(stockwatch, "fetch_fx_pairs", return_value={("USD", "CAD"): 1.35}) as fetch_fx:
            total_now, abs_change, pct_change, missing = stockwatch.compute_totals(positions, quotes, "CAD")

        fetch_fx.assert_called_once_with([("USD", "CAD")])
        self.assertEqual([], missing)
        self.assertAlmostEqual(270.0, total_now)
        self.assertAlmostEqual(27.0, abs_change)
        self.assertAlmostEqual(27.0 / 243.0 * 100.0, pct_change)

    def test_compute_totals_skips_cross_currency_position_when_fx_missing(self):
        positions = [{"symbol": "GOOG", "shares": 2}]
        quotes = {
            "GOOG": {
                "regularMarketPrice": 100,
                "regularMarketPreviousClose": 90,
                "currency": "USD",
            }
        }

        with patch.object(stockwatch, "fetch_fx_pairs", return_value={}):
            total_now, abs_change, pct_change, missing = stockwatch.compute_totals(positions, quotes, "CAD")

        self.assertEqual(["GOOG (USD/CAD)"], missing)
        self.assertEqual(0.0, total_now)
        self.assertEqual(0.0, abs_change)
        self.assertEqual(0.0, pct_change)

    def test_compute_position_details_converts_to_base_currency(self):
        positions = [{"symbol": "GOOG", "shares": 2}]
        quotes = {
            "GOOG": {
                "regularMarketPrice": 100,
                "regularMarketPreviousClose": 90,
                "currency": "USD",
            }
        }

        details = stockwatch.compute_position_details(positions, quotes, "CAD", {("USD", "CAD"): 1.35})

        self.assertEqual(1, len(details))
        self.assertEqual("USD", details[0]["currency"])
        self.assertAlmostEqual(1.35, details[0]["fx_rate"])
        self.assertAlmostEqual(270.0, details[0]["value_now"])
        self.assertAlmostEqual(243.0, details[0]["value_prev"])


if __name__ == "__main__":
    unittest.main()
