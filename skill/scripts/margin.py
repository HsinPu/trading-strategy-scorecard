"""Scope each execution check and keep projections separate from real shortfalls."""
from inputs import keys, number, require

PROFILES = {
    "generic": "capital,gap,delay,liquidity,data_gap,native,paper",
    "stocks": "cash_limit,corporate_actions,delay,liquidity,survivorship,native,paper",
    "txf": "margin,overnight_gap,delay,rollover,data_gap,native,paper",
    "crypto_spot": "cash_limit,flash_crash,delay,liquidity,exchange_outage,native,paper",
    "crypto_perp": "liquidation,funding,delay,liquidity,exchange_outage,native,paper",
    "intraday": "margin,session_close,delay,liquidity,data_gap,native,paper",
    "portfolio": "shared_capital,joint_drawdown,delay,correlation,data_gap,native,paper",
}

EXPOSURES = ("entry_leverage", "holding_leverage")
RATES = ("initial_rate_pct", "maintenance_rate_pct")


def checklist(m):
    expected = {}
    def add(scope, profile, skip_cash=False):
        for i, key in enumerate(PROFILES[profile].split(","), 1):
            if i != 1 or not skip_cash:
                expected[scope, key] = "F"+str(i)
    for asset in m.get("assets", []):
        s = asset["symbol"]
        require(s != "@account", "reserved account scope")
        profile = asset.get("profile","generic")
        require(profile in PROFILES and profile != "portfolio", "asset profile")
        add(s, profile)
        for trait in asset.get("traits", []):
            require(trait in ("intraday", "margin"), "unknown trait")
            if trait == "intraday":
                add(s, trait, True)
                expected[s, "session_open"] = "F2"
            else:
                expected[s, "margin"] = "F1"
    if len(m.get("assets", [])) > 1 or m.get("portfolio"):
        add("@account", "portfolio")
    return expected


def execution(m, missing):
    expected = checklist(m)
    evidence = {(r["scope"],r["check"]): r for r in m["execution"]}
    require(not set(evidence)-set(expected), "unexpected check or scope")
    checks = {"F"+str(i):[] for i in range(1,8)}
    for (s,key), code in sorted(expected.items()):
        row = evidence.get((s,key), {})
        value = row.get("result") if row.get("source") else None
        checks[code].append(dict(scope=s,check=key,result=value,source=row.get("source")))
    margins = []
    active = [(a["symbol"],a.get("rates")) for a in m["assets"] if
              (a["symbol"], "margin") in expected or (a["symbol"], "liquidation") in expected]
    runs = [("baseline",m.get("base_exposures",{}),True)]
    runs.extend((r["run_id"],r.get("exposures",{}),bool(r.get("fills"))) for r in m["scenarios"] + m["challenges"])
    for rid, positions, traded in runs:
        keys(positions,[s for s,_ in active],rid+" exposures")
        for s,rates in active:
            exposure = positions.get(s)
            if exposure is None and not traded:
                continue
            if exposure is None or not rates:
                missing.append(rid+" "+s+" margin")
                checks["F1"].append(dict(scope=s, check=rid+" margin", result=None, source=None))
                continue
            keys(exposure,EXPOSURES,"leverage")
            keys(rates,RATES,"rates")
            if len(rates)<2 or len(exposure)<2:
                missing.append(rid+" "+s+" incomplete margin")
                continue
            i, h = [number(rates[k],k) for k in RATES]
            a, b = [number(exposure[k],k,0) for k in EXPOSURES]
            require(0 < h <= i <= 100 and ((a>0 and b>0) or
                    (a==b==0 and (not traded or len(m["assets"])>1))), "margin terms")
            used = max(i*a,h*b)
            margins.append(dict(scope=s,run_id=rid, used_pct=used, passed=used<=100,
                                rates=rates, exposure=exposure))
            checks["F1"].append(dict(scope=s,check=rid+" margin",result=used<=100,source="projection"))
    values, unknown, failed = {}, [], []
    for code, items in checks.items():
        known = [x["result"] for x in items]
        values[code] = False if False in known else None if not known or None in known else True
        if not known or None in known:
            unknown.append(code)
            if code not in ("F6","F7"):
                missing.append(code+" evidence")
        if False in known:
            failed.append(code)
    return dict(items=checks, values=values, unknown=unknown, failed=failed, margins=margins,
                state="failed" if failed else "incomplete" if unknown else "passed")
