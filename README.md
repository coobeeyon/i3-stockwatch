# Polybar Stockwatch

A simple Polybar module that shows your portfolio total value, daily percent change, and absolute change, with color and arrow indicating direction.

## Features

- 📋 Real-time portfolio valuation from Yahoo Finance
- 🌍 Multi-currency support with automatic FX conversion
- 📈 Shows daily change vs. previous close (% and absolute)
- 🎨 Color-coded arrows and symbols with desaturated value text
- 🔧 Fully configurable colors, field widths, and display options
- 🔄 Cycling mode rotates through positions + portfolio total
- 📈 Chart emoji and bold/underlined symbols for visual clarity
- 🐛 Debug mode for troubleshooting

## Files

- `config.json.example` — example configuration with portfolio and display settings
- `stockwatch.py` — script that fetches quotes and formats output for Polybar
- `stockwatch.module.ini` — ready-to-include Polybar module snippet

## Configure your portfolio

Copy the example and edit with your positions:

```bash
cp config.json.example config.json
# Edit config.json with your positions and display preferences
```

```json
{
  "base_currency": "CAD",
  "positions": [
    { "symbol": "AAPL", "shares": 10 },
    { "symbol": "MSFT", "shares": 5 },
    { "symbol": "GOOG", "shares": 2 },
    { "symbol": "VUN.TO", "shares": 100 }
  ],
  "display": {
    "cycle": false,
    "colors": {
      "up": "#a3be8c",
      "down": "#bf616a",
      "neutral": "#c0caf5",
      "up_muted": "#7a9a7a",
      "down_muted": "#9a7a7a",
      "neutral_muted": "#8a8a9a"
    },
    "field_widths": {
      "value": 13,
      "percent": 7,
      "abs_change": 10
    }
  }
}
```

Notes:
- `base_currency` determines the display currency (USD, CAD, EUR, etc.)
- Positions in other currencies are automatically converted using current FX rates
- For Toronto Stock Exchange symbols, use the `.TO` suffix (e.g., `VUN.TO`)
- Daily change is computed vs. previous close using Yahoo Finance data

### Display Settings

#### Cycling
- `cycle`: When `true`, cycles through individual positions **plus portfolio total**
  - Each position is shown with bold/underlined symbol and chart emoji (📈)
  - Portfolio total is included as the last item in the cycle
  - Fixed-width formatting ensures consistent display size

#### Colors
- `colors`: Customize colors for symbols/arrows and value text
  - `up`, `down`, `neutral`: Vibrant colors for symbol and arrow (hex codes)
  - `up_muted`, `down_muted`, `neutral_muted`: Desaturated colors for value text
  - All color values should be hex codes (e.g., `#a3be8c`)
  - If omitted, sensible Nord-inspired defaults are used

#### Field Widths
- `field_widths`: Customize fixed-width formatting for consistent display
  - `value`: Width for currency value (default: 13, handles $999,999.99)
  - `percent`: Width for percentage change (default: 7, handles ±99.99%)
  - `abs_change`: Width for absolute change (default: 10, handles ±$999.99)
  - Adjust these if you need more/less space for your portfolio values

## Test run (fish)

### Total portfolio view (default)
```fish path=null start=null
./stockwatch.py --config ./config.json
```

You should see output like:

```text path=null start=null
%{F#a3be8c}▲ $12,345.67 (+0.85%, +$104.56)%{F-}
```

(Note: The default non-cycling mode shows a simpler format without the emoji and bold symbol)

### Cycling through positions

You can enable cycling in your `config.json` by setting `"cycle": true`, or override it via CLI:

```fish path=null start=null
./stockwatch.py --config ./config.json --cycle
```

This cycles through each position (plus portfolio total), showing one at a time:

```text path=null start=null
📈 %{F#a3be8c}%{T4}%{u}   AAPL%{u-}%{T-} ▲%{F-} %{F#7a9a7a}   $1,850.50 ( +1.20%,   +$22.10)%{F-}
```

Each time the script runs, it shows the next position in your portfolio, with:
- 📈 Chart emoji prefix
- Bold and underlined symbol (color-coded)
- Vibrant arrow indicating direction
- Desaturated value text with hint of color
- Fixed-width formatting for consistent display size
- Portfolio TOTAL included as last item in rotation

### CLI Overrides

All display settings in `config.json` can be overridden via CLI arguments:

```fish path=null start=null
# Force cycling on (overrides config)
./stockwatch.py --config ./config.json --cycle

# Force cycling off (overrides config)
./stockwatch.py --config ./config.json --no-cycle

# Override colors
./stockwatch.py --config ./config.json --color-up "#98c379" --color-down "#e06c75"
```

## Add to Polybar

1) Include the module in your Polybar config. Either copy the contents of `stockwatch.module.ini` into your config, or reference it. Minimal snippet (update paths to match your installation):

**Total portfolio view:**
```ini path=null start=null
[module/stockwatch]
type = custom/script
exec = /path/to/i3-stockwatch/stockwatch.py --config /path/to/i3-stockwatch/config.json
interval = 60
```

**Cycling through positions:**

You can enable cycling in your `config.json` (`"cycle": true`) with a shorter interval, or use the CLI flag:

```ini path=null start=null
[module/stockwatch-cycle]
type = custom/script
exec = /path/to/i3-stockwatch/stockwatch.py --config /path/to/i3-stockwatch/config.json --cycle
interval = 5
```

With cycling mode, use a shorter interval (e.g., 5 seconds) so positions rotate through regularly.

**Important:** For cycling mode to display properly with bold/underlined symbols, ensure your Polybar config has:

```ini path=null start=null
; In your [bar/...] section
underline-size = 2
underline-color = ${colors.primary}

; In your fonts section
font-0 = "JetBrains Mono Nerd Font:size=12;2"
font-1 = "Noto Color Emoji:scale=10;2"
font-2 = "JetBrains Mono Nerd Font:style=Bold:size=12;2"
font-3 = "JetBrains Mono Nerd Font:style=Bold:size=14;2"  ; Larger bold for symbols
```

2) Add the module(s) to your bar's module list, e.g.:

```ini path=null start=null
modules-right = stockwatch stockwatch-cycle
```

You can use both modes simultaneously, or just one.

3) Reload Polybar.

### Customizing Display

**Colors:** Set in `config.json` under `display.colors`, or override via CLI:

```fish path=null start=null
./stockwatch.py --config ./config.json \
  --color-up "#98c379" \
  --color-down "#e06c75" \
  --color-neutral "#abb2bf"
```

Note: CLI only overrides the main colors (up/down/neutral), not the muted variants. To customize muted colors, edit `config.json`.

**Field Widths:** Adjust in `config.json` under `display.field_widths` to accommodate larger/smaller values:

```json
"field_widths": {
  "value": 15,      // Increase for larger portfolio values
  "percent": 8,     // Increase for larger percentage swings
  "abs_change": 12  // Increase for larger daily changes
}
```

## Debug Mode

Use the `--debug` flag to see detailed output:

```bash
./stockwatch.py --config ./config.json --debug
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

### Cycling Mode

When using `--cycle`, the script:
- Maintains state in `~/.cache/stockwatch-cycle-*.state` (one state file per portfolio config)
- Rotates through all positions **plus portfolio total** on each invocation
- Shows format: `📈 **SYMBOL** ▲ $X,XXX.XX (+X.XX%, +$XX.XX)` with:
  - Chart emoji prefix
  - Bold, underlined, right-aligned symbol
  - Vibrant color for symbol and arrow
  - Desaturated color for values (with hint of red/green)
  - Fixed-width formatting for stable display
- Automatically wraps back to the first position after showing all (including total)

### Known Issues

- The script uses the current FX rate for both current and previous values, so FX rate changes don't affect the daily delta (only stock price movements do)

## Credits

Developed with assistance from [Warp Terminal](https://www.warp.dev/) AI features.

## License

MIT License

Copyright (c) 2025 Coobeeyon Development Limited

See [LICENSE](LICENSE) file for full details.
