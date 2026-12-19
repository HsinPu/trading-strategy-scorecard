"""Price-sensitive margin screen on the same engine paths as the volatility tests."""

import math

EXPOSURES = ("entry_leverage", "holding_leverage")
RATES = ("initial_rate_pct", "maintenance_rate_pct")
MARGIN_PROFILES = ("txf", "intraday", "crypto_perp")


def check_exposures(row, finite, *, active=True):
    # Optional in legacy files. A supplied observation must have both ratios.
    values = [row.get(k) for k in EXPOSURES]
    if all(v is None for v in values):
        return
    for v in values:
        if not finite(v) or (v <= 0 if active else v != 0):
            raise ValueError("provide both leverage ratios, positive when active, zero if inactive")


def validate_margin(obj, finite):
    if obj is None:
        return
    if not isinstance(obj, dict) or set(obj).difference(RATES + EXPOSURES):
        raise ValueError("invalid margin_stress fields")
    check_exposures(obj, finite)
    initial, maintenance = (obj.get(k) for k in RATES)
    if initial is None and maintenance is None:
        return
    if not all(finite(v) for v in (initial, maintenance)) or not 0 < maintenance <= initial <= 100:
        raise ValueError("margin rates must satisfy 0 < maintenance <= initial <= 100")


def margin_screen(profile, r, grid, required):
    model = r.get("margin_stress") or {}
    applies = profile in MARGIN_PROFILES or any(v is not None for v in model.values())
    if not applies:
        return None
    missing, observations, breaches = [], [], []
    rates = [model.get(k) for k in RATES]
    if None in rates:
        missing.append("rates")
    for x in sorted({1, *required, *grid}):
        row = model if x == 1 else grid.get(x)
        if not row or (x != 1 and not row["trades"]) or row.get(EXPOSURES[0]) is None:
            if x == 1 or x in required or (row and row["trades"]):
                missing.append(f"{x:g}x")
            continue
        if None in rates:
            continue
        entry, holding = (row[k] * rate for k, rate in zip(EXPOSURES, rates))
        if not math.isfinite(entry) or not math.isfinite(holding):
            raise ValueError("margin utilization overflow")
        if max(entry, holding) > 100 + 1e-9:
            breaches.append(x)
        observations.append(dict(multiple=x, initial_pct=entry, maintenance_pct=holding))
    return dict(initial_rate_pct=rates[0], maintenance_rate_pct=rates[1],
                observations=observations, over_capacity=breaches, missing=missing,
                passed=False if breaches else None if missing else True)
