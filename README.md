# Polybar Stockwatch

A simple Polybar module that shows your portfolio total value, daily percent change, and absolute change, with color and arrow indicating direction.

## Features

- 📊 Real-time portfolio valuation from Yahoo Finance
- 🌍 Multi-currency support with automatic FX conversion
- 📈 Shows daily change vs. previous close (% and absolute)
- 🎨 Color-coded arrows (green ▲ up, red ▼ down)
- 🔧 Configurable refresh interval
- 🐛 Debug mode for troubleshooting

## Files

- `portfolio.json.example` — example portfolio configuration
- `stockwatch.py` — script that fetches quotes and formats output for Polybar
- `stockwatch.module.ini` — ready-to-include Polybar module snippet

## Configure your portfolio

Copy the example and edit with your positions:

```bash
cp portfolio.json.example portfolio.json
# Edit portfolio.json with your positions
```

```json
{
  "base_currency": "CAD",
  "positions": [
    { "symbol": "AAPL", "shares": 10 },
    { "symbol": "MSFT", "shares": 5 },
    { "symbol": "GOOG", "shares": 2 },
    { "symbol": "VUN.TO", "shares": 100 }
  ]
}
```

Notes:
- `base_currency` determines the display currency (USD, CAD, EUR, etc.)
- Positions in other currencies are automatically converted using current FX rates
- For Toronto Stock Exchange symbols, use the `.TO` suffix (e.g., `VUN.TO`)
- Daily change is computed vs. previous close using Yahoo Finance data

## Test run (fish)

```fish path=null start=null
./stockwatch.py --config ./portfolio.json
```

You should see output like:

```text path=null start=null
%{F#a3be8c}▲ $12,345.67 (+0.85%, +$104.56)%{F-}
```

## Add to Polybar

1) Include the module in your Polybar config. Either copy the contents of `stockwatch.module.ini` into your config, or reference it. Minimal snippet:

```ini path=/path/to/i3-stockwatch/stockwatch.module.ini start=1
[module/stockwatch]
type = custom/script
exec = /path/to/i3-stockwatch/stockwatch.py --config /path/to/i3-stockwatch/portfolio.json
interval = 60
```

2) Add `stockwatch` to your bar's module list, e.g.:

```ini path=null start=null
modules-right = stockwatch
```

3) Reload Polybar.

### Optional colors
You can override colors if they don't match your theme:

```fish path=null start=null
./stockwatch.py --config ./portfolio.json \
  --color-up "#98c379" \
  --color-down "#e06c75" \
  --color-neutral "#abb2bf"
```

## Debug Mode

Use the `--debug` flag to see detailed output:

```bash
./stockwatch.py --config ./portfolio.json --debug
```

This will show:
- FX rates being used
- Per-position breakdown (shares, price, currency, FX rate, value)
- Total calculations

## Troubleshooting

- **Output shows `N/A`**: Check internet connectivity and verify symbols are valid
- **Value seems too low**: Check debug output to verify FX rates are correct
- **Missing symbols**: Run with `--debug` to see which quotes failed to fetch
- **Stale data**: Yahoo Finance may have delays; increase the `interval` in polybar config

### Known Issues

- The script uses the current FX rate for both current and previous values, so FX rate changes don't affect the daily delta (only stock price movements do)

## Credits

Developed with assistance from [Warp Terminal](https://www.warp.dev/) AI features.

## License

MIT License

Copyright (c) 2025 Coobeeyon Development Limited

See [LICENSE](LICENSE) file for full details.
