import sys, json, io, contextlib
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import bot, pandas as pd
p0 = bot.CONFIG["strategy"]
data = {s: bot.bars(s, "10y") for s in p0["universe"]}
def split(d, a, b): return {s: df[(df.index >= a) & (df.index < b)] for s, df in d.items()}
periods = {"2016-2020": ("2016-01-01", "2021-01-01"), "2021-2026": ("2021-01-01", "2027-01-01")}
rows = []
for rsi in (5, 10, 15):
    for k in (2.0, 2.5, 3.5):
        p = dict(p0, rsi_entry=rsi, atr_stop=k)
        for name, (a, b) in periods.items():
            with contextlib.redirect_stdout(io.StringIO()):
                t = bot.backtest(p, data=split(data, a, b), verbose=False)
            w = t[t.ret > 0]
            rows.append({"rsi": rsi, "stop_atr": k, "periode": name, "n": len(t),
                         "gain%": round(len(w)/len(t)*100), "moy%": round(100*t.ret.mean(), 3),
                         "PF": round(w.ret.sum() / -t[t.ret <= 0].ret.sum(), 2)})
print(pd.DataFrame(rows).pivot_table(index=["rsi", "stop_atr"], columns="periode", values=["moy%", "PF", "n"]).to_string())
