# Currency Conversion

`stockwatch.py` values every position in the configured `base_currency`.

Quote currency comes from Yahoo Finance quote data, defaulting to `USD` when the quote omits a currency. For each quote currency that differs from `base_currency`, the script fetches a Yahoo FX pair like `USDCAD=X`.

`resolve_fx_rate()` is the shared guard for total mode and cycling mode. Same-currency positions use `1.0`; cross-currency positions require a positive FX rate. Missing, zero, negative, or invalid FX rates return `None`, so the position is skipped instead of being counted at par.

Regression coverage lives in `tests/test_currency_conversion.py`. The tests assert that a USD `GOOG` position converts to CAD with a supplied `USD/CAD` rate and that a missing `USD/CAD` rate is not treated as `1.0`.
