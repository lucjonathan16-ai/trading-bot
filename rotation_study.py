#!/usr/bin/env python3
"""Etude du 2026-12-10 : rotation mensuelle (5 plus fortes sur 6 mois, au-dessus de la SMA200)
contre la strategie de tendance, au niveau du portefeuille, achat a la cloture, risque 0,25 %,
frais 5 pb par cote, sur actions et ETF, periodes A/B/C.  python3 rotation_study.py
"""
import sys, json, itertools, pandas as pd, numpy as np
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import portfolio as P
COST=P.COST
cfg=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'research_universe.json')))
sp=None
etf=P.load(sorted(set(cfg['etfs']+['SPY'])))
stk=P.load(sorted(set(cfg['stocks']+['SPY'])))

def rot(data,start,end,regime=True,top=5,risk=0.0025,k=2.0,trail=3.0,max_pct=0.15):
    spy=data['SPY']; syms=[s for s in data if s!='SPY']
    F=lambda c: pd.DataFrame({s:data[s][c] for s in syms})
    close=F('close'); low=F('low').reindex(close.index); opn=F('open').reindex(close.index)
    atr=F('atr').reindex(close.index); sma=F('sma200').reindex(close.index)
    mom=close/close.shift(126)-1
    reg=(spy.close>spy.sma200).reindex(close.index).fillna(False)
    days=close.index[(close.index>=start)&(close.index<end)]
    cash,pos,curve,rs=100000.0,{},[],[]
    for i,d in enumerate(days[:-1]):
        nd=days[i+1]
        eq=cash+sum(p['q']*close.at[d,s] for s,p in pos.items() if not np.isnan(close.at[d,s]))
        if nd.month!=d.month:  # dernier jour du mois : reequilibrage a la cloture
            ok=(close.loc[d]>sma.loc[d])
            m=mom.loc[d][ok].dropna().sort_values(ascending=False)
            want=list(m.index[:top]) if (not regime or reg.at[d]) else []
            for s in list(pos):
                if s not in want:
                    x=close.at[d,s]*(1-COST); p=pos.pop(s); cash+=p['q']*x; rs.append((x-p['in'])/p['r'])
            for s in want:
                if s in pos: continue
                e=close.at[d,s]*(1+COST); a=atr.at[d,s]
                if np.isnan(e) or np.isnan(a) or a<=0: continue
                q=int(min(eq*risk/(k*a),eq*max_pct/e,cash*0.95/e))
                if q<1: continue
                cash-=q*e; pos[s]={'q':q,'in':e,'r':k*a,'stop':e-k*a,'hi':close.at[d,s]}
        for s in list(pos):
            p=pos[s]; lo,op=low.at[nd,s],opn.at[nd,s]
            if not np.isnan(lo) and lo<=p['stop']:
                x=min(op,p['stop'])*(1-COST); cash+=p['q']*x; rs.append((x-p['in'])/p['r']); del pos[s]; continue
            c=close.at[nd,s]
            if not np.isnan(c):
                p['hi']=max(p['hi'],c); p['stop']=max(p['stop'],p['hi']-trail*atr.at[nd,s])
        val=sum(p['q']*close.at[nd,s] for s,p in pos.items() if not np.isnan(close.at[nd,s]))
        curve.append(cash+val)
    e=pd.Series(curve,index=days[1:]); y=(e.index[-1]-e.index[0]).days/365.25
    return round(100*((e.iloc[-1]/1e5)**(1/y)-1),2), round(100*(e/e.cummax()-1).min(),1), len(rs), round(float(np.mean(rs)),2) if rs else 0

rows=[]
for uni,rg in itertools.product(['etfs','stocks'],[True,False]):
    data=etf if uni=='etfs' else stk
    row={'univers':uni,'filtre':rg}
    for n,(a,z) in P.PERIODS.items():
        an,dd,nt,R=rot(data,pd.Timestamp(a),pd.Timestamp(z),rg)
        row[n]=an; row[n+'dd']=dd; row[n+'R']=R
    row['AB']=round((row['A']*5+row['B']*4)/9,2); rows.append(row)
# reference : strategie en place, test fidele, risque 0,25 %
spy=stk['SPY']; ref={'univers':'EN PLACE tendance','filtre':True}
for n,(a,z) in P.PERIODS.items():
    r=P.simulate(stk,spy,pd.Timestamp(a),pd.Timestamp(z),50,2.0,3.0,True,risk=0.0025,entry='close')
    ref[n]=r['an%']; ref[n+'dd']=r['dd%']; ref[n+'R']=r['R_moy']
ref['AB']=round((ref['A']*5+ref['B']*4)/9,2); rows.append(ref)
pd.set_option('display.width',250)
print(pd.DataFrame(rows).sort_values('AB',ascending=False).to_string(index=False))
