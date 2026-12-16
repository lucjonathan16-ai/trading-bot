#!/usr/bin/env python3
"""Etude crypto (ajoutee le 2026-12-16) : BTC et ETH, donnees quotidiennes Yahoo.

Rejoue ce que ferait le bot : il ne passe que les jours de semaine (lundi-vendredi),
achete a la cloture, mais son stop chez Alpaca agit tous les jours (week-ends compris).
Frais Alpaca crypto : 0,25 % par ordre. Taille : 0,25 % du capital risque par trade,
15 % max par position, comme pour les actions.

Strategies testees :
  - cassure : cloture > plus haut de cloture des N jours ; stop 2 ATR puis suiveur k ATR
  - moyenne : cloture > SMA M ; sortie si cloture < SMA M ou au stop (2 ATR puis suiveur k ATR)
Choix sur A+B (moyenne des rendements annuels), confirmation sur C sans reajuster.

  python3 crypto_study.py
"""
import itertools
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot  # noqa: E402

COST = 0.0025
RISK, MAX_PCT = 0.0025, 0.15
PERIODS = {"A": ("2016-01-01", "2021-01-01"), "B": ("2021-01-01", "2025-01-01"),
           "C": ("2025-01-01", "2027-01-01")}
ASSETS = ["BTC-USD", "ETH-USD"]


def daily(symbol):
    """Cours quotidiens depuis 2015. Attention : range=max chez Yahoo renvoie des barres MENSUELLES."""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    r = bot.requests.get(url, params={"period1": 1420070400, "period2": 4102444800, "interval": "1d"},
                         headers=bot.UA, timeout=30)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame({"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"]},
                      index=pd.to_datetime(res["timestamp"], unit="s").normalize()).dropna()
    df = df[~df.index.duplicated(keep="last")]
    assert (df.index[1:] - df.index[:-1]).max() <= pd.Timedelta(days=5), "donnees non quotidiennes"
    return df


def load():
    return {s: bot.indicators(daily(s)) for s in ASSETS}


def simulate(data, a, z, kind, n, trail):
    """Simulation jour par jour du compte (100 000 $), les deux cryptos ensemble."""
    a, z = pd.Timestamp(a), pd.Timestamp(z)
    cash, pos, curve, trades = 100000.0, {}, [], []
    days = sorted(set().union(*[d.index for d in data.values()]))
    days = [d for d in days if a <= d < z]
    for d in days:
        # 1) stops chez Alpaca : tous les jours
        for s in list(pos):
            df = data[s]
            if d not in df.index:
                continue
            r = df.loc[d]
            p = pos[s]
            if r.low <= p["stop"]:
                px = min(r.open, p["stop"]) * (1 - COST)
                cash += p["qty"] * px
                trades.append((px - p["in"]) / p["risk"])
                del pos[s]
        # 2) passage du bot : jours de semaine seulement, a la cloture
        if d.weekday() < 5:
            equity = cash + sum(p["qty"] * data[s].loc[d].close for s, p in pos.items() if d in data[s].index)
            for s, df in data.items():
                if d not in df.index:
                    continue
                i = df.index.get_loc(d)
                if i < 210:
                    continue
                r = df.iloc[i]
                c = r.close
                if kind == "cassure":
                    signal = c > df.close.iloc[i - n:i].max()
                    exit_signal = False
                else:
                    sma = df.close.iloc[i - n + 1:i + 1].mean()
                    signal = c > sma
                    exit_signal = c < sma
                if s in pos:
                    p = pos[s]
                    p["hi"] = max(p["hi"], c)
                    p["stop"] = max(p["stop"], p["hi"] - trail * r.atr)
                    if exit_signal or c <= p["stop"]:
                        px = c * (1 - COST)
                        cash += p["qty"] * px
                        trades.append((px - p["in"]) / p["risk"])
                        del pos[s]
                elif signal and not np.isnan(r.atr):
                    risk_ps = 2.0 * r.atr
                    qty = min(equity * RISK / risk_ps, equity * MAX_PCT / c, cash * 0.95 / c)
                    if qty * c > 10:
                        px = c * (1 + COST)
                        cash -= qty * px
                        pos[s] = {"qty": qty, "in": px, "risk": risk_ps, "stop": c - risk_ps, "hi": c}
        val = cash + sum(p["qty"] * data[s].loc[d].close for s, p in pos.items() if d in data[s].index)
        curve.append((d, val))
    eq = pd.Series(dict(curve))
    years = max((eq.index[-1] - eq.index[0]).days / 365.25, 0.1)
    ann = (eq.iloc[-1] / eq.iloc[0]) ** (1 / years) - 1
    dd = (eq / eq.cummax() - 1).min()
    return {"an%": round(100 * ann, 2), "baisse%": round(100 * dd, 1),
            "R_moy": round(float(np.mean(trades)), 2) if trades else 0.0, "n": len(trades)}


def main():
    data = load()
    rows = []
    grid = [("cassure", n, k) for n, k in itertools.product((20, 50, 100), (2.5, 3.0, 4.0))] + \
           [("moyenne", m, k) for m, k in itertools.product((50, 100, 200), (2.5, 3.0, 4.0))]
    for kind, n, k in grid:
        row = {"strategie": f"{kind} {n} / suiveur {k}"}
        for name, (a, z) in PERIODS.items():
            r = simulate(data, a, z, kind, n, k)
            row.update({f"{name} an%": r["an%"], f"{name} baisse%": r["baisse%"],
                        f"{name} R": r["R_moy"], f"{name} n": r["n"]})
        rows.append(row)
    res = pd.DataFrame(rows)
    res["A+B"] = (res["A an%"] + res["B an%"]) / 2
    res = res.sort_values("A+B", ascending=False)
    pd.set_option("display.width", 250)
    print(res.to_string(index=False))
    best = res.iloc[0]
    print(f"\nChoisi sur A+B : {best.strategie} -> C {best['C an%']} %/an (baisse {best['C baisse%']} %)")
    print(f"Variantes positives sur C : {(res['C an%'] > 0).sum()} / {len(res)}")
    # reference : achat-conservation de 15 % du capital en BTC et ETH (7,5 % chacun)
    for name, (a, z) in PERIODS.items():
        rets = []
        for s, df in data.items():
            sub = df[(df.index >= a) & (df.index < z)].close
            rets.append(sub.iloc[-1] / sub.iloc[0])
        yrs = (min(pd.Timestamp(z), pd.Timestamp.now()) - pd.Timestamp(a)).days / 365.25
        total = 0.85 + 0.075 * sum(rets)
        print(f"Reference {name} (15 % en BTC+ETH conserves) : {100 * (total ** (1 / yrs) - 1):+.2f} %/an")


if __name__ == "__main__":
    main()
