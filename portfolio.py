#!/usr/bin/env python3
"""Simulation au niveau du portefeuille, comme le bot reel (ajoute le 2026-12-08).

research.py mesure chaque trade isolement, sur tous les signaux. Le bot reel, lui, a
5 positions au plus, classe les candidats par force sur 6 mois et dimensionne a 0,5 %
de risque (15 % max par ligne). Ce script rejoue cela jour par jour, frais compris
(5 pb par cote), et donne le rendement annuel et la pire baisse par periode A/B/C.

  python3 portfolio.py [stocks|etfs]   # grille de reglages : choisir sur A+B, confirmer sur C

2026-12-09 : option entry="close" (achat a la cloture du jour du signal, comme le bot qui
achete vers 15 h 40) ; c'est la reference pour la grille. entry="open" (ouverture du
lendemain, ancien test) gardee pour comparaison : elle flattait la periode B. log=[] recoit
le detail des trades.
"""
import contextlib
import io
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bot  # noqa: E402

COST = 0.0005
PERIODS = {"A": ("2016-01-01", "2021-01-01"), "B": ("2021-01-01", "2025-01-01"),
           "C": ("2025-01-01", "2027-01-01")}


def load(symbols):
    data = {}
    for s in symbols:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                data[s] = bot.indicators(bot.bars(s, "10y"))
        except Exception as e:
            print("skip", s, e)
    return data


def simulate(data, spy, start, end, breakout=50, k=2.0, trail=3.0, regime=True,
             risk=0.005, max_pos=5, max_pct=0.15, rank="mom", seed=0, entry="open", log=None):
    syms = [s for s in data if s != "SPY"]
    close = pd.DataFrame({s: data[s].close for s in syms})
    opn = pd.DataFrame({s: data[s].open for s in syms}).reindex(close.index)
    low = pd.DataFrame({s: data[s].low for s in syms}).reindex(close.index)
    atr = pd.DataFrame({s: data[s].atr for s in syms}).reindex(close.index)
    sma200 = pd.DataFrame({s: data[s].sma200 for s in syms}).reindex(close.index)
    hiN = close.rolling(breakout).max().shift()
    mom = close / close.shift(126) - 1
    reg = (spy.close > spy.sma200).reindex(close.index).fillna(False)
    days = close.index[(close.index >= start) & (close.index < end)]
    rng = np.random.RandomState(seed)
    cash, pos, curve, ntr, rs, inv = 100000.0, {}, [], 0, [], []
    for i, d in enumerate(days[:-1]):
        nd = days[i + 1]
        # stops touches pendant la seance suivante
        for s in list(pos):
            p = pos[s]
            lo, op = low.at[nd, s], opn.at[nd, s]
            if np.isnan(lo):
                continue
            if lo <= p["stop"]:
                x = min(op, p["stop"]) * (1 - COST)
                cash += p["q"] * x
                rs.append((x - p["in"]) / p["r"])
                ntr += 1
                if log is not None:
                    log.append({"sym": s, "in_d": p["d"], "out_d": nd, "R": (x - p["in"]) / p["r"],
                                "pl": p["q"] * (x - p["in"])})
                del pos[s]
        # signaux a la cloture d, execution a l'ouverture nd
        eq = cash + sum(p["q"] * close.at[d, s] for s, p in pos.items()
                        if not np.isnan(close.at[d, s]))
        if (not regime or reg.at[d]) and len(pos) < max_pos:
            sig = (close.loc[d] > hiN.loc[d]) & (close.loc[d] > sma200.loc[d])
            cands = mom.loc[d][sig].drop(list(pos), errors="ignore").dropna()
            if rank == "mom":  # le plus fort sur 6 mois d'abord (regle du bot au 2026-12-08)
                order = cands.sort_values(ascending=False).index
            elif rank == "lowmom":  # le moins etire d'abord
                order = cands.sort_values().index
            else:  # tirage au hasard, pour mesurer l'effet du classement
                order = cands.sample(frac=1, random_state=rng).index
            for s in order[: max_pos - len(pos)]:
                # "open" : ouverture du lendemain ; "close" : cloture du jour du signal
                # (le bot reel achete vers 15 h 40, donc proche de la cloture)
                e = (opn.at[nd, s] if entry == "open" else close.at[d, s]) * (1 + COST)
                a = atr.at[d, s]
                if np.isnan(e) or np.isnan(a) or a <= 0:
                    continue
                q = int(min(eq * risk / (k * a), eq * max_pct / e, cash * 0.95 / e))
                if q < 1:
                    continue
                cash -= q * e
                pos[s] = {"q": q, "in": e, "r": k * a, "stop": e - k * a, "hi": close.at[d, s], "d": d}
        if entry == "close":  # entree a la cloture de d : le stop peut deja etre touche en nd
            for s in [s for s in pos if pos[s]["d"] == d]:
                p = pos[s]
                lo, op = low.at[nd, s], opn.at[nd, s]
                if not np.isnan(lo) and lo <= p["stop"]:
                    x = min(op, p["stop"]) * (1 - COST)
                    cash += p["q"] * x
                    rs.append((x - p["in"]) / p["r"])
                    ntr += 1
                    if log is not None:
                        log.append({"sym": s, "in_d": d, "out_d": nd, "R": (x - p["in"]) / p["r"],
                                    "pl": p["q"] * (x - p["in"])})
                    del pos[s]
        # stop suiveur recalcule sur la cloture de nd
        for s, p in pos.items():
            c = close.at[nd, s]
            if not np.isnan(c):
                p["hi"] = max(p["hi"], c)
                p["stop"] = max(p["stop"], p["hi"] - trail * atr.at[nd, s])
        val = sum(p["q"] * close.at[nd, s] for s, p in pos.items() if not np.isnan(close.at[nd, s]))
        curve.append(cash + val)
        inv.append(val / (cash + val))
    eqc = pd.Series(curve, index=days[1:])
    years = (eqc.index[-1] - eqc.index[0]).days / 365.25
    cagr = (eqc.iloc[-1] / 100000) ** (1 / years) - 1
    dd = (eqc / eqc.cummax() - 1).min()
    return {"an%": round(100 * cagr, 2), "dd%": round(100 * dd, 1), "trades": ntr,
            "R_moy": round(float(np.mean(rs)), 2) if rs else 0.0,
            "investi%": round(100 * float(np.mean(inv)))}


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cfg = json.load(open(os.path.join(here, "research_universe.json")))
    which = sys.argv[1] if len(sys.argv) > 1 else "stocks"
    data = load(sorted(set(cfg[which] + ["SPY"])))
    spy = data["SPY"]
    rows = []
    for b, t, rg in itertools.product([20, 50, 100], [2.5, 3.0, 4.0], [True, False]):
        row = {"breakout": b, "trail": t, "regime": rg}
        for name, (a, z) in PERIODS.items():
            r = simulate(data, spy, pd.Timestamp(a), pd.Timestamp(z), b, 2.0, t, rg, entry="close")
            row.update({f"{name}_an%": r["an%"], f"{name}_dd%": r["dd%"],
                        f"{name}_R": r["R_moy"], f"{name}_inv%": r["investi%"]})
        row["AB_an%"] = round((row["A_an%"] * 5 + row["B_an%"] * 4) / 9, 2)
        rows.append(row)
        print(row, flush=True)
    res = pd.DataFrame(rows).sort_values("AB_an%", ascending=False)
    pd.set_option("display.width", 250)
    print("\n", res.to_string(index=False))
    for name, (a, z) in PERIODS.items():
        c = spy.close[(spy.index >= a) & (spy.index < z)]
        yrs = (c.index[-1] - c.index[0]).days / 365.25
        print(f"SPY {name}: {100*((c.iloc[-1]/c.iloc[0])**(1/yrs)-1):.1f}%/an, "
              f"dd {100*(c/c.cummax()-1).min():.1f}%")


if __name__ == "__main__":
    main()
