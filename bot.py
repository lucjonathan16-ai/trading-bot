#!/usr/bin/env python3
"""Bot de paper trading Alpaca.

STRATEGIE EN PLACE depuis le 2026-12-17 (demande de l'utilisateur : « fais le plus d'argent
possible, aucune limite ») : TQQQ avec filtre, fonction tqqq(). 100 % du capital en TQQQ quand
QQQ est au-dessus de sa SMA200, sinon tout en cash. Les strategies ci-dessous sont desactivees.

Strategie en place : ROTATION (fonction rotation()), adoptee le 2026-12-10, hebdomadaire
avec tampon depuis le 2026-12-14.
  - Dernier jour de bourse de la semaine : classement des actions de l'univers au-dessus de leur
    SMA200 par force sur 6 mois. Achat des 5 premieres (places libres seulement) ; une position
    n'est vendue que si elle sort des 10 premieres (keep_top). Pas de filtre SPY.
  - Stop 2 x ATR14 a l'entree, puis stop suiveur 3 x ATR14 chaque jour ; risque 0,25 %, 15 % max.

Crypto (depuis le 2026-12-16, fonction crypto()) : BTC/USD et ETH/USD au-dessus de leur SMA50,
  stop 2 ATR puis suiveur 4 ATR, sortie sous la SMA50 ; meme risque (0,25 %) et plafond (15 %).
Limites : 10 positions au total (accord ecrit du 2026-12-16), dont 5 actions au plus.

Ancienne strategie (2026-12-07 au 2026-12-09) : suivi de tendance, gardee dans le code (name "trend").
  - Univers : 60 grandes actions americaines (config.json).
  - Filtre  : aucun achat si SPY est sous sa moyenne 200 jours.
  - Entree  : cours au-dessus du plus haut de cloture des 50 derniers jours et de la SMA200.
              Classement des candidats par force sur 6 mois.
  - Stop    : 2 x ATR14 a l'entree, puis stop suiveur = plus haut cloture - 3 x ATR14,
              remonte chaque jour chez Alpaca (jamais baisse).
  - Taille  : 0,25 % du capital risque par trade (config.json, reduit le 2026-12-08), 15 % max par position, 5 positions max.
Les positions ouvertes avec l'ancienne strategie RSI(2) (client_order_id "rsi2-")
gardent leur sortie d'origine.

Commandes :
  python3 bot.py run        # un passage : stops, sorties, puis entrees
  python3 bot.py review     # bilan
  python3 research.py       # comparaison des strategies, frais compris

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
def last_buy(symbol):
    """Dernier achat execute sur ce symbole chez Alpaca (ordre parent)."""
    orders = alpaca("GET", "/orders", params={"status": "closed", "symbols": symbol,
                                              "side": "buy", "limit": 20})
    filled = [o for o in orders if o.get("filled_at")]
    return max(filled, key=lambda o: o["filled_at"]) if filled else None


def open_stop(symbol):
    for o in alpaca("GET", "/orders", params={"status": "open", "symbols": symbol}):
        if o["side"] == "sell" and o["type"] in ("stop", "stop_limit"):
            return o
    return None


def close_position(s, pos, price, reason):
    for o in alpaca("GET", "/orders", params={"status": "open", "symbols": s}):
        if o["side"] == "sell":
            alpaca("DELETE", f"/orders/{o['id']}")
    time.sleep(1)
    alpaca("DELETE", f"/positions/{s}")
    log({"type": "exit", "symbol": s, "price": price, "reason": reason,
         "entry": float(pos["avg_entry_price"]), "qty": pos["qty"],
         "pl": float(pos["unrealized_pl"]), "pl_pct": float(pos["unrealized_plpc"])})


def manage_exit(s, pos, p):
    buy = last_buy(s)
    cid = (buy or {}).get("client_order_id", "")
    df = bars(s, "2y")
    price = df.attrs["last_price"] or df.close.iloc[-1]
    df.loc[df.index[-1], "close"] = price
    df = indicators(df)
    r = df.iloc[-1]
    if cid.startswith("rsi2-"):  # ancienne strategie : sortie au-dessus de la SMA5
        if price > r.sma5:
            close_position(s, pos, price, f"RSI2 : cours {price:.2f} > SMA5 {r.sma5:.2f}")
        elif held_days(s) >= 10:
            close_position(s, pos, price, "RSI2 : duree max 10 jours")
        return
    # suivi de tendance : stop suiveur = plus haut cloture depuis l'entree - trail x ATR
    since = pd.Timestamp(buy["filled_at"][:10]) if buy else df.index[-1]
    hi = df.loc[df.index >= since, "close"].max()
    trail = round(hi - p["trail_atr"] * r.atr, 2)
    stop_order = open_stop(s)
    cur = float(stop_order["stop_price"]) if stop_order else 0.0
    if price <= max(trail, cur):
        close_position(s, pos, price, f"Tendance : cours {price:.2f} <= stop {max(trail, cur):.2f}")
        return
    if stop_order and trail > cur:
        alpaca("PATCH", f"/orders/{stop_order['id']}", json={"stop_price": str(trail)})
        log({"type": "trail", "symbol": s, "old_stop": cur, "new_stop": trail, "high": round(hi, 2)})
    elif not stop_order:  # securite : toute position doit avoir un stop
        alpaca("POST", "/orders", json={"symbol": s, "qty": pos["qty"], "side": "sell",
                                        "type": "stop", "stop_price": str(trail),
                                        "time_in_force": "gtc"})
        log({"type": "stop_restored", "symbol": s, "stop": trail})


def run(p):
    clock = alpaca("GET", "/clock")
    if not clock["is_open"]:
        print("Marche ferme, prochaine ouverture:", clock["next_open"])
        return
    if p.get("name") == "tqqq_filter":
        tqqq(p)
        return
    acct = alpaca("GET", "/account")
    equity = float(acct["equity"])
    cash = float(acct["cash"])
    positions = {x["symbol"]: x for x in alpaca("GET", "/positions")}
    open_orders = alpaca("GET", "/orders", params={"status": "open", "limit": 500})
    pending = {o["symbol"] for o in open_orders if o["side"] == "buy"}
    print(f"Capital {equity:.2f}  cash {cash:.2f}  positions {list(positions)}")

    # 1) Sorties et stops suiveurs
    for s, pos in positions.items():
        if pos.get("asset_class") == "crypto":
            continue  # gere par crypto()
        try:
            manage_exit(s, pos, p)
        except Exception as e:
            print("erreur sortie", s, e)
            log({"type": "error", "symbol": s, "where": "exit", "msg": str(e)[:300]})
    positions = {x["symbol"]: x for x in alpaca("GET", "/positions")}

    # 2) Entrees
    if equity < p.get("min_equity", 90000):
        print(f"Capital {equity:.2f} sous le plancher : aucune nouvelle entree")
        log({"type": "halt", "equity": equity})
        return
    crypto(p, equity, cash, len(positions) + len(pending))
    acct = alpaca("GET", "/account")
    cash = float(acct["cash"])
    positions = {x["symbol"]: x for x in alpaca("GET", "/positions")}
    if p.get("name") == "rotation":
        rotation(p, equity, cash, positions, pending)
        return
    if p.get("regime_filter", True):
        spy = indicators(bars("SPY", "2y"))
        spy_px = spy.attrs["last_price"] or spy.close.iloc[-1]
        if spy_px < spy.sma200.iloc[-1]:
            print(f"Filtre de marche : SPY {spy_px:.2f} < SMA200 {spy.sma200.iloc[-1]:.2f}, pas d'achat")
            return
    slots = p["max_positions"] - len(positions) - len(pending)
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
        prior_hi = df.close.iloc[-(p["breakout_days"] + 1):-1].max()  # plus haut hors jour courant
        df.loc[df.index[-1], "close"] = price
        df = indicators(df)
        r = df.iloc[-1]
        if price > prior_hi and price > r.sma200 and len(df) > 130:
            mom = price / df.close.iloc[-127] - 1  # force sur 6 mois pour classer
            candidates.append((-mom, s, price, r.atr, prior_hi))
    candidates.sort()
    print("Candidats:", [(c[1], f"{-100*c[0]:.0f}%") for c in candidates])

    for negmom, s, price, atr, prior_hi in candidates[:slots]:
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
                 "client_order_id": f"trend-{s}-{int(time.time())}"}
        o = alpaca("POST", "/orders", json=order)
        cash -= qty * price
        log({"type": "entry", "strategy": "trend", "symbol": s, "qty": qty, "price": price,
             "stop": stop, "breakout_of": round(prior_hi, 2), "mom6m_pct": round(-100 * negmom, 1),
             "atr": round(atr, 2), "risk_usd": round(qty * risk_per_share, 2),
             "order_id": o.get("id")})


def is_rebalance_day(period="week"):
    """Vrai si aujourd'hui est le dernier jour de bourse de la semaine ("week") ou du mois
    ("month"), d'apres le calendrier Alpaca (gere les jours feries)."""
    today = datetime.now(timezone.utc).date()
    end = (pd.Timestamp(today) + pd.Timedelta(days=10)).date().isoformat()
    cal = alpaca("GET", "/calendar", params={"start": today.isoformat(), "end": end})
    days = [c["date"] for c in cal]
    if not days or days[0] != today.isoformat():
        return False
    if len(days) < 2:
        return True
    if period == "month":
        return days[1][:7] != days[0][:7]
    week = lambda x: pd.Timestamp(x).isocalendar()[1]
    return week(days[1]) != week(days[0])


def last_trading_day_of_month():
    """Vrai si aujourd'hui est le dernier jour de bourse du mois (calendrier Alpaca)."""
    today = datetime.now(timezone.utc).date()
    end = (pd.Timestamp(today) + pd.Timedelta(days=10)).date().isoformat()
    cal = alpaca("GET", "/calendar", params={"start": today.isoformat(), "end": end})
    days = [c["date"] for c in cal]
    if not days or days[0] != today.isoformat():
        return False
    return len(days) < 2 or days[1][:7] != days[0][:7]


def rotation(p, equity, cash, positions, pending):
    """Rotation (adoptee le 2026-12-10, hebdomadaire avec tampon depuis le 2026-12-14).

    Le jour de reequilibrage (config "rebalance" : week ou month) : classement des actions de l'univers au-dessus de leur
    SMA200 par force sur 6 mois ; on achete parmi les `top` premieres. Les positions "rot-" sorties
    des `keep_top` premieres sont vendues ; les nouvelles sont achetees avec un stop OTO a 2 ATR, puis le stop
    suiveur a 3 ATR s'applique chaque jour (manage_exit). Pas de filtre SPY (etude du 2026-12-10).
    """
    period = p.get("rebalance", "week")
    if not is_rebalance_day(period):
        print(f"Rotation : pas le jour de reequilibrage ({period}), aucune entree")
        return
    ranked = []
    for s in p["universe"]:
        if s in p.get("blacklist", []):
            continue
        try:
            df = bars(s, "2y")
        except Exception as e:
            print("skip", s, e)
            continue
        price = df.attrs["last_price"] or df.close.iloc[-1]
        df.loc[df.index[-1], "close"] = price
        df = indicators(df)
        r = df.iloc[-1]
        if len(df) > 130 and price > r.sma200:
            ranked.append((-(price / df.close.iloc[-127] - 1), s, price, r.atr))
    ranked.sort()
    want = [c[1] for c in ranked[: p.get("top", 5)]]
    keep = [c[1] for c in ranked[: p.get("keep_top", p.get("top", 5))]]  # tampon (2026-12-14)
    print("Rotation, classement:", [(c[1], f"{-100*c[0]:.0f}%") for c in ranked[:10]])
    # 1) vendre les positions de rotation sorties du classement
    for s, pos in list(positions.items()):
        cid = (last_buy(s) or {}).get("client_order_id", "")
        if cid.startswith("rot-") and s not in keep:
            price = float(pos["current_price"])
            close_position(s, pos, price, f"Rotation : {s} hors des {len(keep)} premiers")
            cash += float(pos["qty"]) * price
            del positions[s]
    # 2) acheter les nouvelles, dans la limite de max_positions
    stocks = [s for s, x in positions.items() if x.get("asset_class") != "crypto"]
    slots = min(p.get("stock_max_positions", 5) - len(stocks) - len(pending),
                p["max_positions"] - len(positions) - len(pending))
    for negmom, s, price, atr in ranked[: p.get("top", 5)]:
        if slots <= 0:
            break
        if s in positions or s in pending:
            continue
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
                 "client_order_id": f"rot-{s}-{int(time.time())}"}
        o = alpaca("POST", "/orders", json=order)
        cash -= qty * price
        slots -= 1
        log({"type": "entry", "strategy": "rotation", "symbol": s, "qty": qty, "price": price,
             "stop": stop, "mom6m_pct": round(-100 * negmom, 1), "atr": round(atr, 2),
             "risk_usd": round(qty * risk_per_share, 2), "order_id": o.get("id")})


# ---------- Crypto (ajoutee le 2026-12-16, accord ecrit de l'utilisateur pour 10 positions) ----------
def crypto_positions():
    return {x["symbol"]: x for x in alpaca("GET", "/positions") if x.get("asset_class") == "crypto"}


def crypto_stop_order(order_symbol):
    for o in alpaca("GET", "/orders", params={"status": "open", "symbols": order_symbol}):
        if o["side"] == "sell" and o["type"] in ("stop_limit", "stop"):
            return o
    return None


def place_crypto_stop(order_symbol, qty, stop, buf):
    return alpaca("POST", "/orders", json={
        "symbol": order_symbol, "qty": str(qty), "side": "sell", "type": "stop_limit",
        "stop_price": f"{stop:.2f}", "limit_price": f"{stop * (1 - buf):.2f}", "time_in_force": "gtc"})


def crypto(p, equity, cash, n_positions):
    """BTC et ETH : au-dessus de la SMA50 -> achat ; stop 2 ATR puis suiveur 4 ATR ; sortie sous la SMA50.

    Etude : crypto_study.py (2026-12-16), +7,3 / +3,8 / +2,3 %/an sur A/B/C, frais 0,25 % compris.
    Alpaca n'accepte pas d'ordre OTO en crypto : achat au marche, puis stop_limit GTC separe.
    """
    c = p.get("crypto", {})
    if not c.get("enabled"):
        return
    held = crypto_positions()
    for order_symbol, ysym in c["assets"].items():
        psym = order_symbol.replace("/", "")
        try:
            df = bars(ysym, "2y")
            price = df.attrs["last_price"] or df.close.iloc[-1]
            df.loc[df.index[-1], "close"] = price
            df = indicators(df)
            sma = df.close.iloc[-c["sma"]:].mean()
            atr = df.atr.iloc[-1]
            if psym in held:
                pos = held[psym]
                buy = last_buy(order_symbol)
                since = pd.Timestamp(buy["filled_at"][:10]) if buy else df.index[-1]
                hi = df.loc[df.index >= since, "close"].max()
                trail = round(hi - c["trail_atr"] * atr, 2)
                so = crypto_stop_order(order_symbol)
                cur = float(so["stop_price"]) if so else 0.0
                reason = None
                if price < sma:
                    reason = f"Crypto : cours {price:.2f} < SMA{c['sma']} {sma:.2f}"
                elif price <= max(trail, cur):
                    reason = f"Crypto : cours {price:.2f} <= stop {max(trail, cur):.2f}"
                if reason:
                    if so:
                        alpaca("DELETE", f"/orders/{so['id']}")
                        time.sleep(1)
                    alpaca("DELETE", f"/positions/{psym}")
                    log({"type": "exit", "strategy": "crypto", "symbol": order_symbol, "price": price,
                         "reason": reason, "entry": float(pos["avg_entry_price"]), "qty": pos["qty"],
                         "pl": float(pos["unrealized_pl"]), "pl_pct": float(pos["unrealized_plpc"])})
                    n_positions -= 1
                elif not so:  # securite : toute position doit avoir un stop
                    place_crypto_stop(order_symbol, pos["qty_available"] or pos["qty"], max(trail, cur), c["limit_buffer"])
                    log({"type": "stop_restored", "symbol": order_symbol, "stop": max(trail, cur)})
                elif trail > cur:
                    alpaca("PATCH", f"/orders/{so['id']}", json={
                        "stop_price": f"{trail:.2f}", "limit_price": f"{trail * (1 - c['limit_buffer']):.2f}"})
                    log({"type": "trail", "symbol": order_symbol, "old_stop": cur, "new_stop": trail,
                         "high": round(hi, 2)})
                continue
            if price <= sma:
                print(f"Crypto {order_symbol} : {price:.2f} sous la SMA{c['sma']} {sma:.2f}, pas d'achat")
                continue
            if n_positions >= p["max_positions"]:
                print("Crypto : nombre max de positions atteint")
                continue
            stop = price - c["atr_stop"] * atr
            qty = round(min(equity * p["risk_pct"] / (price - stop),
                            equity * p["max_pos_pct"] / price, cash * 0.95 / price), 6)
            if qty * price < 10:
                continue
            o = alpaca("POST", "/orders", json={"symbol": order_symbol, "qty": str(qty), "side": "buy",
                                                "type": "market", "time_in_force": "gtc",
                                                "client_order_id": f"cry-{psym}-{int(time.time())}"})
            for _ in range(20):  # attendre l'execution avant de poser le stop
                time.sleep(1)
                o = alpaca("GET", f"/orders/{o['id']}")
                if o["status"] == "filled":
                    break
            if o["status"] != "filled":
                log({"type": "error", "symbol": order_symbol, "where": "crypto_buy",
                     "msg": f"achat non execute ({o['status']}), stop a poser au prochain passage"})
                continue
            time.sleep(1)
            held_qty = crypto_positions().get(psym, {}).get("qty_available") or o["filled_qty"]
            place_crypto_stop(order_symbol, held_qty, stop, c["limit_buffer"])
            cash -= float(o["filled_qty"]) * float(o["filled_avg_price"])
            n_positions += 1
            log({"type": "entry", "strategy": "crypto", "symbol": order_symbol, "qty": held_qty,
                 "price": float(o["filled_avg_price"]), "stop": round(stop, 2), "sma": round(sma, 2),
                 "atr": round(atr, 2), "risk_usd": round(float(held_qty) * (price - stop), 2),
                 "order_id": o["id"]})
        except Exception as e:
            print("erreur crypto", order_symbol, e)
            log({"type": "error", "symbol": order_symbol, "where": "crypto", "msg": str(e)[:300]})


# ---------- TQQQ avec filtre (strategie unique depuis le 2026-12-17, demande de l'utilisateur) ----------
def tqqq(p):
    """100 % du capital en TQQQ quand QQQ cloture au-dessus de sa SMA200, sinon tout en cash.

    Test (2016-2026, frais 0,1 % par bascule) : +31,5 %/an, pire baisse -55 %
    (A +41,6 / B +34,5 / C +4,2 %/an). Pas de stop : le filtre est la seule sortie.
    """
    t = p["tqqq"]
    acct = alpaca("GET", "/account")
    equity = float(acct["equity"])
    positions = {x["symbol"]: x for x in alpaca("GET", "/positions")}
    # 1) tout ce qui n'est pas TQQQ est vendu (anciennes strategies)
    for s, pos in positions.items():
        if s == t["symbol"]:
            continue
        # les stops OTO sont des ordres enfants : il faut nested=true pour les voir et les annuler
        for o in alpaca("GET", "/orders", params={"status": "open", "nested": "true", "limit": 500}):
            for x in [o] + (o.get("legs") or []):
                if x["symbol"] == s and x["status"] in ("new", "accepted", "held", "pending_new",
                                                         "partially_filled"):
                    try:
                        alpaca("DELETE", f"/orders/{x['id']}")
                    except RuntimeError as e:
                        print("annulation", s, e)
        for _ in range(30):  # une annulation peut rester "pending_cancel" quelques secondes
            time.sleep(2)
            if not alpaca("GET", "/orders", params={"status": "open", "symbols": s}):
                break
        alpaca("DELETE", f"/positions/{s}")
        log({"type": "exit", "strategy": "tqqq", "symbol": s, "reason": "nouvelle strategie TQQQ",
             "qty": pos["qty"], "pl": float(pos["unrealized_pl"]), "pl_pct": float(pos["unrealized_plpc"])})
    # 2) filtre de tendance sur QQQ
    q = bars(t["filter_symbol"], "2y")
    qpx = q.attrs["last_price"] or q.close.iloc[-1]
    q.loc[q.index[-1], "close"] = qpx
    sma = q.close.iloc[-t["sma"]:].mean()
    invested = qpx > sma
    held = positions.get(t["symbol"])
    value = float(held["market_value"]) if held else 0.0
    print(f"{t['filter_symbol']} {qpx:.2f} / SMA{t['sma']} {sma:.2f} -> {'investi' if invested else 'cash'} ; "
          f"{t['symbol']} detenu {value:.0f} $")
    if not invested:
        if held:
            alpaca("DELETE", f"/positions/{t['symbol']}")
            log({"type": "exit", "strategy": "tqqq", "symbol": t["symbol"],
                 "reason": f"{t['filter_symbol']} {qpx:.2f} < SMA{t['sma']} {sma:.2f}",
                 "qty": held["qty"], "pl": float(held["unrealized_pl"])})
        return
    time.sleep(2)
    acct = alpaca("GET", "/account")
    equity, cash = float(acct["equity"]), float(acct["cash"])
    target = equity * t["target_pct"]
    missing = target - value
    if missing > equity * t["rebalance_band"] and cash > 10:
        notional = round(min(missing, cash * 0.99), 2)
        o = alpaca("POST", "/orders", json={"symbol": t["symbol"], "notional": str(notional), "side": "buy",
                                            "type": "market", "time_in_force": "day",
                                            "client_order_id": f"tqqq-{int(time.time())}"})
        log({"type": "entry", "strategy": "tqqq", "symbol": t["symbol"], "notional": notional,
             "reason": f"{t['filter_symbol']} {qpx:.2f} > SMA{t['sma']} {sma:.2f}", "order_id": o.get("id")})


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
