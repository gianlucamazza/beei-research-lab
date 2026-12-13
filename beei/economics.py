"""Accounting and explicit units. No valuation or trading recommendation."""
from math import isfinite

def power_gw(hash_th_s, joules_per_th, pue):
    if any(not isfinite(x) or x <= 0 for x in (hash_th_s, joules_per_th, pue)) or pue < 1:
        raise ValueError("positive hashrate/efficiency and PUE >= 1 required")
    return hash_th_s * joules_per_th * pue / 1e9

def break_even(electric_mwh, tariff_usd_mwh, issuance_btc, fees_btc,
               nonenergy_usd_mwh=0, fixed_usd=0):
    v=(electric_mwh,tariff_usd_mwh,issuance_btc,fees_btc,nonenergy_usd_mwh,fixed_usd)
    if any(not isfinite(x) or x<0 for x in v):
        raise ValueError("finite nonnegative inputs required; credit revenue separately")
    revenue_btc=issuance_btc+fees_btc
    if not revenue_btc:
        return {"shutdown_usd_btc": None, "full_usd_btc": None}
    direct=electric_mwh*tariff_usd_mwh
    return {"shutdown_usd_btc": direct/revenue_btc,
            "full_usd_btc": (direct+electric_mwh*nonenergy_usd_mwh+fixed_usd)/revenue_btc}

def implied_difficulty(hash_th_s, blocks_per_day):
    """Coin Metrics estimated hash algebra inverted; diagnostic, not independent data."""
    return hash_th_s * 1e12 * 86400 / (2**32 * blocks_per_day) if blocks_per_day>0 else None
