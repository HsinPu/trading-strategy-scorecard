"""Strict transport shared by the CLI, the replay manifest and the Python API."""
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

VERSION = "4.4.0"
AUDIT = "costs_included lookahead_checked has_oos params_frozen rules_clear known_bias".split()
TABLES = {
    "equity": "date equity flow open_pnl",
    "intraday": "at equity",
    "trades": "trade_id symbol signal_at order_at entry_at exit_at pnl fees risk regime classified_at module_id features stop_distance volatility observed_at fold_id model_id gross slippage units turnover",
    "platform_costs": "start end trades trade_id signal_at entry_at exit_at symbol gross fees slippage units pnl source",
    "selection_replays": "fold_id model_id prefix_id source active_modules modules candidates",
    "execution": "scope check result source",
    "stages": "stage_id strategy_id params_id start end first_seen_at unused source",
    "stress": "kind variant net pf source",
    "walk": "train_end start end is_cagr oos_cagr",
    "candidates": "",
    "scenarios": "run_id plan_id kind level symbols source market_id fills path shortfall first_shortfall_at exposures shock open_change",
    "perturbations": "variant scope change",
    "challenges": "run_id plan_id kind level symbols source market_id fills path shortfall first_shortfall_at exposures open_change parent_id variant cost_multiple delay_bars frictions",
    "bars": "symbol start session at open high low close",
    "extra": "run_id kind level symbols",
    "assets": "symbol market profile traits tick point_value timezone mode targets reference_price reference_at anchor rates entry_ceiling",
}
CONTEXT = "strategy_id params_id account currency unit source frozen_at timezone fill_rule fill_details costs sizing benchmark_pp capital start end".split()
KEYS = set(CONTEXT + AUDIT + list(TABLES) + [
    "version", "schema_version", "max_score", "name", "validation", "risk_control", "regimes", "simulation", "base_exposures",
    "walk_spec", "walk_account", "review_plan", "cost_spec", "selection_audit", "fitted", "funding_line", "base_shortfall", "first_shortfall_at", "warnings", "profit_factor", "portfolio"])
NUMERIC = set("stop_distance volatility equity flow open_pnl pnl fees risk net pf is_cagr oos_cagr level tick point_value reference_price anchor open high low close shock open_change cost_multiple delay_bars gross slippage units turnover trades entry_ceiling".split())
NESTED = set("features traits targets rates symbols fills path frictions exposures result shortfall unused active_modules modules candidates".split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def number(x, field, minimum=None):
    require(type(x) in (int, float) and math.isfinite(x) and (minimum is None or x >= minimum),
            f"{field}: invalid number {x!r}")
    return x


def boolean(x, field):
    require(type(x) is bool, f"{field}: boolean required")
    return x


def label(x, field):
    require(isinstance(x, str) and x.strip(), f"{field}: nonempty text required")
    return x


def keys(row, allowed, name):
    require(isinstance(row, dict), f"{name}: object required")
    extra = set(row) - set(allowed)
    require(not extra, f"{name}: unknown fields {sorted(extra)}")


def instant(x):
    d = datetime.fromisoformat(label(x, "timestamp").replace("Z", "+00:00"))
    require(d.tzinfo is not None, f"UTC offset required for {x}")
    return d.astimezone(timezone.utc)


def utc(x):
    return instant(x).isoformat()


def strict_object(items):
    out = {}
    for k, v in items:
        require(k not in out, f"duplicate key {k}")
        out[k] = v
    return out


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()


def parse(s):
    x = json.loads(s, object_pairs_hook=strict_object)
    canonical(x)
    return x


def unique(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        require(k not in result or canonical(row) == canonical(result[k]), f"conflicting evidence {k}")
        result[k] = row
    return [result[k] for k in sorted(result)]


def csv_rows(name, path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        header = reader.fieldnames or []
        require(header and all(header) and len(header) == len(set(header)), f"{path}: duplicate/empty header")
        if name != "candidates":
            keys(dict.fromkeys(header), TABLES[name].split(), name)
        output = []
        for i, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), f"{path}:{i}: ragged CSV")
            values = {}
            for k, v in row.items():
                try:
                    if not v:
                        values[k] = None
                    elif (name == "candidates" and k != "date") or k in NUMERIC or k in NESTED:
                        values[k] = parse(v)
                    else:
                        values[k] = v
                except ValueError as e:
                    raise ValueError(f"{path}:{i}:{k}: {e}") from e
            output.append(values)
        require(output, f"{path}: empty CSV")
        return output


def validate(m):
    canonical(m)
    keys(m, KEYS, "settings")
    require(m.get("version") == VERSION, "version: v4.4.0 evidence required. Replay older evidence with its original tag.")
    require(m.get("schema_version", 4) == 4 and m.get("max_score", 1000) == 1000, "v4 schema/denominator")
    for k in AUDIT + ["portfolio", "base_shortfall", "fitted"]:
        if m.get(k) is not None:
            boolean(m[k], k)
    if m.get("funding_line") is not None:
        number(m["funding_line"],"funding_line",0)
    for k in ["capital", "unit", "profit_factor", "benchmark_pp"]:
        if m.get(k) is not None:
            number(m[k], k)
            if k != "benchmark_pp":
                require(m[k] >= 0 if k == "profit_factor" else m[k] > 0, k)
    for k in set(CONTEXT + ["name"]) - {"capital", "unit", "benchmark_pp"}:
        if m.get(k) is not None:
            label(m[k], k)
    if m.get("validation") is not None:
        require(m["validation"] in ("historical", "none", "forward", "untouched"), "validation")
    if m.get("fill_rule") is not None:
        require(m["fill_rule"] in ("next_open", "next_close", "next_bar_open", "mixed_next_bar",
                                   "same_close", "event"), "fill_rule")
    for k in ("start", "end"):
        if m.get(k):
            from datetime import date
            require(date.fromisoformat(m[k]).isoformat() == m[k], k+" date")
    for k in ("regimes", "warnings"):
        if k in m:
            require(isinstance(m[k], list) and all(label(x, k) for x in m[k]) and
                    len(m[k]) == len(set(m[k])), k)
    for name, fields in TABLES.items():
        rows = m.get(name, [])
        require(isinstance(rows, list), f"{name}: expected list")
        for row in rows:
            if fields:
                keys(row, fields.split(), name)
            else:
                require(isinstance(row, dict) and "date" in row, "candidate date")
            for k, v in row.items():
                if v is None or (name=="execution" and k=="source" and isinstance(v, str) and not v.strip()):
                    continue
                if k in NUMERIC or (not fields and k != "date"):
                    number(v, k)
                elif k in ("result", "shortfall", "unused"):
                    boolean(v, k)
                elif k not in NESTED:
                    label(v, k)
    if m.get("selection_audit") is not None:
        audit = m["selection_audit"]
        keys(audit, "rounds walk_reused stress_reused trials source".split(), "selection_audit")
        for k in ("rounds", "trials"):
            if audit.get(k) is not None:
                require(type(audit[k]) is int and audit[k] >= int(k == "trials"), "selection_audit."+k)
        for k in ("walk_reused", "stress_reused"):
            if audit.get(k) is not None:
                boolean(audit[k], "selection_audit."+k)
        if audit.get("source") is not None:
            label(audit["source"], "selection_audit.source")
    for name in ("review_plan","cost_spec"):
        if m.get(name) is not None:
            require(isinstance(m[name],dict), name+" must be an object")
    for name, fields in (("simulation", "runs seed maintenance"),
                         ("risk_control", "budget_pct budget_status limit_verified limit_source current_multiple")):
        if name in m:
            keys(m[name], fields.split(), name)


def normalize(m):
    validate(m)
    # validate already rejects nonfinite numbers. Copy once before normalizing.
    m = json.loads(canonical(m), object_pairs_hook=strict_object)
    for section in ("simulation", "risk_control"):
        if section in m:
            m[section] = {k:v for k,v in m[section].items() if v is not None}
    for k in ("frozen_at", "first_shortfall_at"):
        if m.get(k):
            m[k] = utc(m[k])
    ids = dict(assets="symbol", bars="symbol at", equity="date", intraday="at", trades="trade_id",
               selection_replays="fold_id",platform_costs="trade_id" if (m.get("cost_spec") or {}).get("basis")=="platform" else "start",
               stages="stage_id", execution="scope check", scenarios="run_id", extra="run_id",
               challenges="run_id", perturbations="variant", candidates="date", stress="kind variant", walk="start")
    for name, fields in ids.items():
        rows = m.get(name, [])
        for row in rows:
            for key in list(row):
                if row[key] is None or (name=="execution" and key=="source" and not row[key].strip()):
                    row.pop(key)
                elif key == "at" or key.endswith("_at") or (name == "bars" and key == "start"):
                    row[key] = utc(row[key])
                elif key in ("fills", "path"):
                    require(isinstance(row[key], list), key)
                    for item in row[key]:
                        require(isinstance(item,list) and len(item)==(5 if key=="fills" else 2),key+" shape")
                        i = int(key=="fills")
                        item[i] = utc(item[i])
                elif key in ("symbols", "traits"):
                    require(isinstance(row[key], list) and all(label(t, key) for t in row[key])
                            and len(set(row[key])) == len(row[key]), key)
                    row[key].sort()
        m[name] = unique(rows, lambda r: tuple(label(r.get(k), name+"."+k) for k in fields.split()))
    return m
