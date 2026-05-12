# Log

## [2026-05-12] documented | currency conversion invariant

Captured how `stockwatch.py` converts non-base quote currencies into `base_currency`, including the invariant that missing cross-currency FX rates must not be treated as `1.0`.
