#!/usr/bin/env python3
"""Bot de paper trading Alpaca.

Strategie : achat sur repli dans une tendance haussiere (RSI(2), Connors).
  - Univers : grandes capitalisations et ETF tres liquides.
  - Entree  : cours > moyenne 200 jours ET RSI(2) < seuil.
  - Sortie  : cours > moyenne 5 jours, OU stop de protection (k x ATR14),
              OU duree max en jours.
  - Taille  : risque fixe en % du capital par trade, plafond par position.

Commandes :
  python3 bot.py backtest   # teste la strategie sur l'historique
  python3 bot.py run        # un passage : gere les sorties puis les entrees
  python3 bot.py review     # bilan des trades

La cle secrete Alpaca n'est jamais dans ce fichier : le proxy du cloud
l'ajoute a chaque requete. Seul l'identifiant de cle (non secret) est ici.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = json.load(open(os.path.join(HERE, "config.json")))
JOURNAL = os.path.join(HERE, "journal.jsonl")

API = "https://paper-api.alpaca.markets/v2"
HDR = {"APCA-API-KEY-ID": CONFIG["key_id"]}
UA = {"User-Agent": "Mozilla/5.0"}


# ---------- Alpaca ----------
def alpaca(method, path, **kw):
    r = requests.request(method, API + path, headers=HDR, timeout=30, **kw)
    if r.status_code >= 400:
        raise RuntimeError(f"Alpaca {method} {path}: {r.status_code} {r.text[:300]}")
    return r.json() if r.text else {}


# ---------- Donnees ----------
def bars(symbol, rng="2y"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    r = requests.get(url, params={"range": rng, "interval": "1d"}, headers=UA, timeout=30)
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    df = pd.DataFrame(
        {"open": q["open"], "high": q["high"], "low": q["low"], "close": q["close"]},
        index=pd.to_datetime(res["timestamp"], unit="s").normalize(),
    ).dropna()
    df = df[~df.index.duplicated(keep="last")]
    df.attrs["last_price"] = res["meta"].get("regularMarketPrice")
    return df


def indicators(df):
    c = df["close"]
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 2, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 2, adjust=False).mean()
    df["rsi2"] = 100 - 100 / (1 + up / dn.replace(0, np.nan))
    df["sma200"] = c.rolling(200).mean()
    df["sma5"] = c.rolling(5).mean()
    tr = pd.concat(
        [df["high"] - df["low"], (df["high"] - c.shift()).abs(), (df["low"] - c.shift()).abs()],
        axis=1,
    ).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    return df


# ---------- Backtest ----------
def backtest(p, rng="5y", verbose=True, data=None):
    trades = []
    for s in p["universe"]:
        try:
            df = indicators(data[s].copy() if data else bars(s, rng))
        except Exception as e:  # donnee manquante : on passe
            print("skip", s, e)
            continue
        pos = None
        rows = df.dropna()
        for i in range(len(rows) - 1):
            t, row, nxt = rows.index[i], rows.iloc[i], rows.iloc[i + 1]
            if pos is None:
                if row.close > row.sma200 and row.rsi2 < p["rsi_entry"]:
                    entry = nxt.open  # achat a l'ouverture suivante
                    pos = {"in": entry, "stop": entry - p["atr_stop"] * row.atr, "n": 0}
            else:
                pos["n"] += 1
                exit_px = None
                if row.low <= pos["stop"]:
                    exit_px = min(row.open, pos["stop"])
                elif row.close > row.sma5 or pos["n"] >= p["max_days"]:
                    exit_px = nxt.open
                if exit_px is not None:
                    risk = pos["in"] - pos["stop"]
                    trades.append({"s": s, "d": t, "ret": exit_px / pos["in"] - 1,
                                   "R": (exit_px - pos["in"]) / risk, "days": pos["n"]})
                    pos = None
    t = pd.DataFrame(trades)
    if t.empty:
        print("aucun trade")
        return t
    wins = t[t.ret > 0]
    stats = {
        "trades": len(t),
        "taux_gain": round(len(wins) / len(t), 3),
        "gain_moyen_%": round(100 * t.ret.mean(), 3),
        "R_moyen": round(t.R.mean(), 3),
        "profit_factor": round(wins.ret.sum() / -t[t.ret <= 0].ret.sum(), 2),
        "pire_trade_%": round(100 * t.ret.min(), 2),
        "jours_moyens": round(t.days.mean(), 1),
    }
    if verbose:
        print(json.dumps(stats, indent=1))
    return t


# ---------- Journal ----------
def log(event):
    event["ts"] = datetime.now(timezone.utc).isoformat()
    with open(JOURNAL, "a") as f:
        f.write(json.dumps(event) + "\n")
    print("LOG", json.dumps(event))


def held_days(symbol):
    """Jours ouvres depuis le dernier achat execute sur ce symbole (lu chez Alpaca)."""
    orders = alpaca("GET", "/orders", params={"status": "closed", "symbols": symbol,
                                              "side": "buy", "limit": 20})
    fills = [o["filled_at"][:10] for o in orders if o.get("filled_at")]
    if not fills:
        return 0
    return int(np.busday_count(max(fills), datetime.now(timezone.utc).date().isoformat()))


# ---------- Passage en direct ----------
def run(p):
    clock = alpaca("GET", "/clock")
    if not clock["is_open"]:
        print("Marche ferme, prochaine ouverture:", clock["next_open"])
        return
    acct = alpaca("GET", "/account")
    equity = float(acct["equity"])
    cash = float(acct["cash"])
    positions = {x["symbol"]: x for x in alpaca("GET", "/positions")}
    open_orders = alpaca("GET", "/orders", params={"status": "open", "limit": 500, "nested": "true"})
    pending = {o["symbol"] for o in open_orders if o["side"] == "buy"}
    print(f"Capital {equity:.2f}  cash {cash:.2f}  positions {list(positions)}")

    # 1) Sorties
    for s, pos in positions.items():
        df = indicators(bars(s, "1y"))
        price = df.attrs["last_price"] or df.close.iloc[-1]
        sma5 = df.sma5.iloc[-1]
        n = held_days(s)
        reason = None
        if price > sma5:
            reason = f"cours {price:.2f} > SMA5 {sma5:.2f}"
        elif n >= p["max_days"]:
            reason = f"duree max {n} jours"
        if reason:
            for o in alpaca("GET", "/orders", params={"status": "open", "symbols": s}):
                if o["side"] == "sell":
                    alpaca("DELETE", f"/orders/{o['id']}")
            time.sleep(1)
            alpaca("DELETE", f"/positions/{s}")
            log({"type": "exit", "symbol": s, "price": price, "reason": reason,
                 "entry": float(pos["avg_entry_price"]), "qty": pos["qty"],
                 "pl": float(pos["unrealized_pl"]), "pl_pct": float(pos["unrealized_plpc"])})

    # 2) Entrees
    if equity < p.get("min_equity", 90000):
        print(f"Capital {equity:.2f} sous le plancher : aucune nouvelle entree")
        log({"type": "halt", "equity": equity})
        return
    slots =p["max_positions"] - len(positions) - len(pending)
    if slots <= 0:
        print("Nombre max de positions atteint")
        return
    candidates = []
    for s in p["universe"]:
        if s in positions or s in pending or s in p.get("blacklist", []):
            continue
        try:
            df = bars(s, "2y")
        except Exception as e:
            print("skip", s, e)
            continue
        price = df.attrs["last_price"] or df.close.iloc[-1]
        # la barre du jour est partielle : on la cale sur le dernier prix
        df.loc[df.index[-1], "close"] = price
        r = indicators(df).iloc[-1]
        if price > r.sma200 and r.rsi2 < p["rsi_entry"]:
            candidates.append((r.rsi2, s, price, r.atr, r.sma200))
    candidates.sort()
    print("Candidats:", [(c[1], round(c[0], 1)) for c in candidates])

    for rsi, s, price, atr, sma200 in candidates[:slots]:
        stop = round(price - p["atr_stop"] * atr, 2)
        risk_per_share = price - stop
        qty = int(min(equity * p["risk_pct"] / risk_per_share,
                      equity * p["max_pos_pct"] / price,
                      cash * 0.95 / price))
        if qty < 1:
            continue
        order = {"symbol": s, "qty": str(qty), "side": "buy", "type": "market",
                 "time_in_force": "gtc", "order_class": "oto",
                 "stop_loss": {"stop_price": str(stop)},
                 "client_order_id": f"rsi2-{s}-{int(time.time())}"}
        o = alpaca("POST", "/orders", json=order)
        cash -= qty * price
        log({"type": "entry", "symbol": s, "qty": qty, "price": price, "stop": stop,
             "rsi2": round(rsi, 1), "sma200": round(sma200, 2), "atr": round(atr, 2),
             "risk_usd": round(qty * risk_per_share, 2), "order_id": o.get("id")})


# ---------- Bilan ----------
def review():
    acct = alpaca("GET", "/account")
    print(f"Capital {float(acct['equity']):.2f}  (depart 100000)")
    if os.path.exists(JOURNAL):
        ev = [json.loads(l) for l in open(JOURNAL)]
        ex = [e for e in ev if e["type"] == "exit"]
        if ex:
            pl = [e["pl"] for e in ex]
            print(f"{len(ex)} trades clotures, gagnants {sum(x > 0 for x in pl)}, P&L {sum(pl):.2f}")
            for e in ex:
                print(f"  {e['symbol']}: {e['pl']:+.2f} ({100*e['pl_pct']:+.2f}%) - {e['reason']}")
    for pos in alpaca("GET", "/positions"):
        print(f"  ouvert {pos['symbol']} x{pos['qty']} P&L {float(pos['unrealized_pl']):+.2f}")


if __name__ == "__main__":
    p = CONFIG["strategy"]
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    {"backtest": lambda: backtest(p), "run": lambda: run(p), "review": review}[cmd]()
