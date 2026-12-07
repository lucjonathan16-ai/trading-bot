#!/usr/bin/env python3
"""Comparaison de strategies, frais compris, avec periode finale reservee.

Mesure en R (1 R = le risque pris a l'entree). Avec un risque fixe par trade,
le rendement du compte est environ risk_pct x somme des R.
  python3 research.py
"""
import contextlib
import io
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot  # noqa: E402

COST = 0.0005  # 5 points de base par cote (frais + glissement)
PERIODS = {"A 2016-2020": ("2016-01-01", "2021-01-01"),
           "B 2021-2024": ("2021-01-01", "2025-01-01"),
           "C 2025-2026 (reservee)": ("2025-01-01", "2027-01-01")}


def prep(df):
    df = bot.indicators(df.copy())
    c = df["close"]
    df["hi50"] = c.rolling(50).max().shift()
    df["sma50"] = c.rolling(50).mean()
    return df


def trades_rsi2(df, regime, rsi_entry=10, k=2.0, max_days=10):
    out, pos = [], None
    rows = df.dropna()
    for i in range(len(rows) - 1):
        t, r, n = rows.index[i], rows.iloc[i], rows.iloc[i + 1]
        if pos is None:
            ok = regime is None or regime.get(t, False)
            if ok and r.close > r.sma200 and r.rsi2 < rsi_entry:
                e = n.open * (1 + COST)
                pos = {"in": e, "risk": k * r.atr, "stop": e - k * r.atr, "n": 0, "t": t}
        else:
            pos["n"] += 1
            x = None
            if r.low <= pos["stop"]:
                x = min(r.open, pos["stop"])
            elif r.close > r.sma5 or pos["n"] >= max_days:
                x = n.open
            if x is not None:
                x *= 1 - COST
                out.append({"t": pos["t"], "R": (x - pos["in"]) / pos["risk"], "days": pos["n"]})
                pos = None
    return out


def trades_trend(df, regime, k=2.0, trail=3.0):
    out, pos = [], None
    rows = df.dropna()
    for i in range(len(rows) - 1):
        t, r, n = rows.index[i], rows.iloc[i], rows.iloc[i + 1]
        if pos is None:
            ok = regime is None or regime.get(t, False)
            if ok and r.close > r.hi50 and r.close > r.sma200:
                e = n.open * (1 + COST)
                pos = {"in": e, "risk": k * r.atr, "stop": e - k * r.atr, "hi": r.close,
                       "n": 0, "t": t}
        else:
            pos["n"] += 1
            pos["hi"] = max(pos["hi"], r.close)
            pos["stop"] = max(pos["stop"], pos["hi"] - trail * r.atr)
            if r.low <= pos["stop"]:
                x = min(r.open, pos["stop"]) * (1 - COST)
                out.append({"t": pos["t"], "R": (x - pos["in"]) / pos["risk"], "days": pos["n"]})
                pos = None
    return out


def summarize(tr, years):
    if tr.empty:
        return {"n": 0}
    w = tr[tr.R > 0]
    return {"n": len(tr), "gain%": round(100 * len(w) / len(tr)),
            "R_moy": round(tr.R.mean(), 3),
            "PF": round(w.R.sum() / max(1e-9, -tr[tr.R <= 0].R.sum()), 2),
            "R_par_an": round(tr.R.sum() / years, 1)}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cfg = json.load(open(os.path.join(here, "research_universe.json")))
    data = {}
    for s in sorted(set(cfg["stocks"] + cfg["etfs"] + ["SPY"])):
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                data[s] = prep(bot.bars(s, "10y"))
        except Exception as e:
            print("skip", s, e)
    spy = data["SPY"]
    regime = (spy.close > spy.sma200).to_dict()
    strategies = {
        "RSI2": lambda df: trades_rsi2(df, None),
        "RSI2+regime": lambda df: trades_rsi2(df, regime),
        "Tendance": lambda df: trades_trend(df, None),
        "Tendance+regime": lambda df: trades_trend(df, regime),
    }
    rows, monthly = [], {}
    for uname, syms in (("ETF seuls", cfg["etfs"]), ("Actions", cfg["stocks"]),
                        ("Tout", cfg["etfs"] + cfg["stocks"])):
        for sname, f in strategies.items():
            tr = pd.DataFrame([x for s in syms if s in data for x in f(data[s])])
            if uname == "Tout":
                monthly[sname] = tr.set_index("t").R.resample("ME").sum()
            for pname, (a, b) in PERIODS.items():
                sub = tr[(tr.t >= a) & (tr.t < b)]
                years = (min(pd.Timestamp(b), pd.Timestamp.now()) - pd.Timestamp(a)).days / 365
                rows.append({"univers": uname, "strategie": sname, "periode": pname,
                             **summarize(sub, years)})
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    for v in ("PF", "R_moy", "R_par_an", "n"):
        print(f"\n== {v}")
        print(res.pivot_table(index=["univers", "strategie"], columns="periode", values=v).to_string())
    corr = pd.DataFrame(monthly).fillna(0).corr()
    print("\ncorrelation mensuelle (Tout) :\n", corr.round(2).to_string())


if __name__ == "__main__":
    main()
