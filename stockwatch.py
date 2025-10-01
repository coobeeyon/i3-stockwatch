#!/usr/bin/env python3
# Copyright (c) 2025 Coobeeyon Development Limited
# Licensed under the MIT License. See LICENSE file in the project root.

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
import urllib.error
from typing import Dict, Any, List, Tuple, Set, Optional

YAHOO_ENDPOINT = "https://query1.finance.yahoo.com/v7/finance/quote"

DEFAULT_COLORS = {
    "up": "#a3be8c",       # green
    "down": "#bf616a",     # red
    "neutral": "#c0caf5",  # light blue/neutral
}

CURRENCY_SYMBOL = {
    "USD": "$",
    "CAD": "C$",
    "EUR": "€",
    "GBP": "£",
    "JPY": "¥",
}


def load_portfolio(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "positions" not in data:
        raise ValueError("Invalid portfolio.json: expected object with 'positions' key")
    positions = data.get("positions", [])
    if not isinstance(positions, list) or not positions:
        raise ValueError("portfolio.json 'positions' must be a non-empty array")
    # Normalize symbols and validate shares
    norm_positions = []
    for p in positions:
        sym = str(p.get("symbol", "")).strip().upper()
        shares = p.get("shares")
        try:
            shares = float(shares)
        except Exception:
            raise ValueError(f"Invalid shares for {p}: must be a number")
        if not sym:
            raise ValueError(f"Invalid symbol in position: {p}")
        if shares <= 0:
            continue  # ignore zero or negative
        norm_positions.append({"symbol": sym, "shares": shares})
    if not norm_positions:
        raise ValueError("No valid positions in portfolio.json")
    # Prefer base_currency if provided, otherwise fallback to legacy 'currency'
    base_currency = str(data.get("base_currency") or data.get("currency", "USD")).upper()
    return {"base_currency": base_currency, "positions": norm_positions}


def fetch_quotes(symbols: List[str]) -> Dict[str, Dict[str, Any]]:
    """Try Yahoo v7 quote endpoint; on failure (e.g., 401), fall back to v8 chart per symbol."""
    out: Dict[str, Dict[str, Any]] = {}
    try:
        # Primary: v7 quote endpoint (batch)
        params = {"symbols": ",".join(symbols)}
        url = f"{YAHOO_ENDPOINT}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.load(resp)
        result = payload.get("quoteResponse", {}).get("result", [])
        for r in result:
            sym = str(r.get("symbol", "")).upper()
            if not sym:
                continue
            out[sym] = r
        # If we got any results, return them
        if out:
            return out
    except urllib.error.HTTPError as e:
        # Intentionally fall through to v8
        pass
    except Exception:
        # Any other error: fall through to v8
        pass

    # Fallback: v8 chart endpoint per symbol
    for sym in symbols:
        chart_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=1d&interval=1m"
        req = urllib.request.Request(chart_url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                payload = json.load(resp)
            results = payload.get("chart", {}).get("result") or []
            if not results:
                continue
            meta = results[0].get("meta", {})
            reg = meta.get("regularMarketPrice")
            prev = meta.get("previousClose") or meta.get("chartPreviousClose")
            if reg is None and results[0].get("indicators"):  # try last quote close if needed
                quotes = results[0]["indicators"].get("quote") or []
                closes = quotes[0].get("close") if quotes else None
                if closes:
                    # take last non-null close
                    for v in reversed(closes):
                        if v is not None:
                            reg = v
                            break
            out[sym] = {
                "symbol": sym,
                "regularMarketPrice": reg,
                "regularMarketPreviousClose": prev,
                "currency": meta.get("currency") or None,
            }
        except Exception:
            # Skip symbol on failure
            continue
    return out


def fetch_fx_pairs(pairs: List[Tuple[str, str]]) -> Dict[Tuple[str, str], float]:
    """Fetch FX rates for currency pairs using Yahoo (e.g., USDCAD=X). Returns mapping (from,to)->rate."""
    rates: Dict[Tuple[str, str], float] = {}
    if not pairs:
        return rates
    # Deduplicate and build Yahoo symbols
    uniq: Set[Tuple[str, str]] = set((a.upper(), b.upper()) for a, b in pairs if a and b and a.upper() != b.upper())
    if not uniq:
        return rates
    
    # Try v7 API first
    yahoo_syms = [f"{a}{b}=X" for a, b in uniq]
    try:
        params = {"symbols": ",".join(yahoo_syms)}
        url = f"{YAHOO_ENDPOINT}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            payload = json.load(resp)
        result = payload.get("quoteResponse", {}).get("result", [])
        by_symbol = {str(r.get("symbol", "")).upper(): r for r in result}
        for a, b in uniq:
            sym = f"{a}{b}=X"
            r = by_symbol.get(sym)
            v = None
            if r:
                v = r.get("regularMarketPrice") or r.get("bid") or r.get("ask") or r.get("regularMarketPreviousClose")
            try:
                rates[(a, b)] = float(v) if v is not None else None  # type: ignore
            except Exception:
                rates[(a, b)] = None  # type: ignore
    except Exception:
        # On failure, leave missing entries as None
        for a, b in uniq:
            rates.setdefault((a, b), None)  # type: ignore
    
    # Fallback: try v8 chart API for any missing rates
    for a, b in uniq:
        if rates.get((a, b)) is not None:
            continue
        try:
            fx_sym = f"{a}{b}=X"
            chart_url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(fx_sym)}?range=1d&interval=1m"
            req = urllib.request.Request(chart_url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                payload = json.load(resp)
            results = payload.get("chart", {}).get("result") or []
            if results:
                meta = results[0].get("meta", {})
                reg = meta.get("regularMarketPrice") or meta.get("previousClose") or meta.get("chartPreviousClose")
                if reg is not None:
                    rates[(a, b)] = float(reg)
        except Exception:
            pass
    
    return rates


def compute_position_details(positions: List[Dict[str, Any]], quotes: Dict[str, Dict[str, Any]], base_currency: str, fx_rates: Dict[Tuple[str, str], float]) -> List[Dict[str, Any]]:
    """Compute detailed info for each position. Returns list of dicts with position data."""
    def rate(from_ccy: str, to_ccy: str) -> float:
        from_ccy = from_ccy.upper()
        to_ccy = to_ccy.upper()
        if from_ccy == to_ccy:
            return 1.0
        r = fx_rates.get((from_ccy, to_ccy))
        try:
            return float(r) if r not in (None, 0) else 1.0
        except Exception:
            return 1.0
    
    details = []
    for p in positions:
        sym = p["symbol"]
        shares = float(p["shares"])
        q = quotes.get(sym)
        if not q:
            continue
        cur = (q.get("currency") or "USD").upper()
        price = q.get("regularMarketPrice")
        prev = q.get("regularMarketPreviousClose")
        if price is None:
            price = q.get("postMarketPrice") or q.get("preMarketPrice") or 0.0
        if prev is None:
            prev = q.get("previousClose") or 0.0
        try:
            price = float(price)
            prev = float(prev)
        except Exception:
            continue
        
        fx_rate = rate(cur, base_currency)
        value_now = shares * price * fx_rate
        value_prev = shares * prev * fx_rate
        abs_change = value_now - value_prev
        pct_change = (abs_change / value_prev * 100.0) if value_prev > 0 else 0.0
        
        details.append({
            "symbol": sym,
            "shares": shares,
            "price": price,
            "prev_price": prev,
            "currency": cur,
            "fx_rate": fx_rate,
            "value_now": value_now,
            "value_prev": value_prev,
            "abs_change": abs_change,
            "pct_change": pct_change,
        })
    
    return details


def compute_totals(positions: List[Dict[str, Any]], quotes: Dict[str, Dict[str, Any]], base_currency: str, debug: bool = False) -> Tuple[float, float, float, List[str]]:
    # Determine needed FX pairs
    currencies: Set[str] = set()
    for q in quotes.values():
        c = (q.get("currency") or "USD").upper()
        currencies.add(c)
    needed = [(c, base_currency) for c in currencies if c != base_currency]
    fx = fetch_fx_pairs(needed)
    
    if debug:
        print(f"\n=== FX RATES ===", file=sys.stderr)
        for pair, rate in fx.items():
            print(f"{pair[0]}/{pair[1]}: {rate}", file=sys.stderr)

    def rate(from_ccy: str, to_ccy: str) -> float:
        from_ccy = from_ccy.upper()
        to_ccy = to_ccy.upper()
        if from_ccy == to_ccy:
            return 1.0
        r = fx.get((from_ccy, to_ccy))
        try:
            return float(r) if r not in (None, 0) else 1.0
        except Exception:
            return 1.0

    total_now = 0.0
    total_prev = 0.0
    missing: List[str] = []
    
    if debug:
        print(f"\n=== POSITION DETAILS ===", file=sys.stderr)
        print(f"{'Symbol':<10} {'Shares':>8} {'Price':>10} {'Currency':<8} {'Rate':>8} {'Value':>15}", file=sys.stderr)
        print("=" * 70, file=sys.stderr)
    
    for p in positions:
        sym = p["symbol"]
        shares = float(p["shares"])  # already validated
        q = quotes.get(sym)
        if not q:
            missing.append(sym)
            continue
        cur = (q.get("currency") or "USD").upper()
        price = q.get("regularMarketPrice")
        prev = q.get("regularMarketPreviousClose")
        if price is None:
            price = q.get("postMarketPrice") or q.get("preMarketPrice") or 0.0
        if prev is None:
            prev = q.get("previousClose") or 0.0
        try:
            price = float(price)
            prev = float(prev)
        except Exception:
            missing.append(sym)
            continue
        r = rate(cur, base_currency)
        position_value = shares * price * r
        
        if debug:
            print(f"{sym:<10} {shares:>8.0f} {price:>10.4f} {cur:<8} {r:>8.4f} {position_value:>15.2f}", file=sys.stderr)
        
        total_now += shares * price * r
        total_prev += shares * prev * r
    
    abs_change = total_now - total_prev
    pct_change = (abs_change / total_prev * 100.0) if total_prev > 0 else 0.0
    
    if debug:
        print(f"\n{'='*70}", file=sys.stderr)
        print(f"Total Now:  {total_now:>15.2f} {base_currency}", file=sys.stderr)
        print(f"Total Prev: {total_prev:>15.2f} {base_currency}", file=sys.stderr)
        print(f"Change:     {abs_change:>15.2f} ({pct_change:+.2f}%)", file=sys.stderr)
        print(f"{'='*70}\n", file=sys.stderr)
    
    return total_now, abs_change, pct_change, missing


def fmt_currency(v: float, currency: str) -> str:
    sym = CURRENCY_SYMBOL.get(currency.upper(), "$")
    return f"{sym}{v:,.2f}"


def build_output(total_now: float, abs_change: float, pct_change: float, base_currency: str, colors: Dict[str, str]) -> str:
    if abs_change > 1e-9:
        color = colors["up"]
        arrow = "▲"
    elif abs_change < -1e-9:
        color = colors["down"]
        arrow = "▼"
    else:
        color = colors["neutral"]
        arrow = "▪"
    total_str = fmt_currency(total_now, base_currency)
    abs_str = fmt_currency(abs(abs_change), base_currency)
    sign = "+" if abs_change >= 0 else "-"
    pct_str = f"{pct_change:+.2f}%"
    # Polybar color tags
    return f"%{{F{color}}}{arrow} {total_str} ({pct_str}, {sign}{abs_str})%{{F-}}"


def build_position_output(pos: Dict[str, Any], base_currency: str, colors: Dict[str, str]) -> str:
    """Build output string for a single position."""
    abs_change = pos["abs_change"]
    pct_change = pos["pct_change"]
    
    if abs_change > 1e-9:
        color = colors["up"]
        arrow = "▲"
    elif abs_change < -1e-9:
        color = colors["down"]
        arrow = "▼"
    else:
        color = colors["neutral"]
        arrow = "▪"
    
    value_str = fmt_currency(pos["value_now"], base_currency)
    abs_str = fmt_currency(abs(abs_change), base_currency)
    sign = "+" if abs_change >= 0 else "-"
    pct_str = f"{pct_change:+.2f}%"
    
    # Format: [SYMBOL] ▲ $X,XXX.XX (+X.XX%, +$XX.XX)
    return f"%{{F{color}}}[{pos['symbol']}] {arrow} {value_str} ({pct_str}, {sign}{abs_str})%{{F-}}"


def get_cycle_state_file(config_path: str) -> str:
    """Get path to cycle state file based on config file location."""
    import hashlib
    # Use hash of config path to create unique state file per portfolio
    config_hash = hashlib.md5(os.path.abspath(config_path).encode()).hexdigest()[:8]
    return os.path.join(os.path.expanduser("~/.cache"), f"stockwatch-cycle-{config_hash}.state")


def read_cycle_index(state_file: str) -> int:
    """Read the current cycle index from state file."""
    try:
        with open(state_file, "r") as f:
            return int(f.read().strip())
    except (FileNotFoundError, ValueError):
        return 0


def write_cycle_index(state_file: str, index: int) -> None:
    """Write the cycle index to state file."""
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(state_file, "w") as f:
        f.write(str(index))


def main():
    parser = argparse.ArgumentParser(description="Polybar Stockwatch: show portfolio total and daily change")
    parser.add_argument("--config", default=os.environ.get("STOCKWATCH_CONFIG", "./portfolio.json"), help="Path to portfolio JSON file")
    parser.add_argument("--color-up", default=DEFAULT_COLORS["up"], help="Hex color for up move")
    parser.add_argument("--color-down", default=DEFAULT_COLORS["down"], help="Hex color for down move")
    parser.add_argument("--color-neutral", default=DEFAULT_COLORS["neutral"], help="Hex color for no change")
    parser.add_argument("--cycle", action="store_true", help="Cycle through individual positions instead of showing total")
    parser.add_argument("--debug", action="store_true", help="Enable debug output to stderr")
    args = parser.parse_args()

    try:
        portfolio = load_portfolio(args.config)
        positions = portfolio["positions"]
        base_currency = portfolio.get("base_currency", "USD").upper()
        symbols = sorted({p["symbol"].upper() for p in positions})
        quotes = fetch_quotes(symbols)
        # Ensure we have currency on v7 results too
        for q in quotes.values():
            if not q.get("currency"):
                q["currency"] = (q.get("currency") or "USD")
        
        colors = {"up": args.color_up, "down": args.color_down, "neutral": args.color_neutral}
        
        if args.cycle:
            # Cycling mode: show one position at a time
            # First, get FX rates
            currencies: Set[str] = set()
            for q in quotes.values():
                c = (q.get("currency") or "USD").upper()
                currencies.add(c)
            needed = [(c, base_currency) for c in currencies if c != base_currency]
            fx = fetch_fx_pairs(needed)
            
            # Compute all position details
            pos_details = compute_position_details(positions, quotes, base_currency, fx)
            
            if not pos_details:
                print(f"%{{F{colors['neutral']}}}▪ No data%{{F-}}")
                sys.exit(0)
            
            # Get cycle state
            state_file = get_cycle_state_file(args.config)
            cycle_index = read_cycle_index(state_file)
            
            # Wrap around if needed
            if cycle_index >= len(pos_details):
                cycle_index = 0
            
            # Output this position
            current_pos = pos_details[cycle_index]
            out = build_position_output(current_pos, base_currency, colors)
            print(out)
            
            # Increment for next time
            next_index = (cycle_index + 1) % len(pos_details)
            write_cycle_index(state_file, next_index)
            
            if args.debug:
                print(f"Showing position {cycle_index + 1}/{len(pos_details)}: {current_pos['symbol']}", file=sys.stderr)
        else:
            # Total mode: show portfolio total
            total_now, abs_change, pct_change, missing = compute_totals(positions, quotes, base_currency, args.debug)
            out = build_output(total_now, abs_change, pct_change, base_currency, colors)
            print(out)
            # If any symbols missing, write a note to stderr for debugging
            if missing:
                print(f"Missing quote data for: {', '.join(missing)}", file=sys.stderr)
    except Exception as e:
        # Fail gracefully: produce a neutral output so the bar doesn't break
        msg = f"Error: {e}"
        colors = {"up": args.color_up, "down": args.color_down, "neutral": args.color_neutral}
        print(f"%{{F{colors['neutral']}}}▪ N/A%{{F-}}")
        print(msg, file=sys.stderr)
        sys.exit(0)


if __name__ == "__main__":
    main()
