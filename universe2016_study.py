#!/usr/bin/env python3
# Etude du 2026-12-15 : univers fige des grandes capitalisations US de debut 2016 (contre le biais des gagnants).
# Charge les donnees ; la comparaison a ete faite avec les fonctions de rotation_study.py et portfolio.py.
import sys, json, pandas as pd, numpy as np
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import portfolio as P
# ~60 plus grosses capitalisations US debut 2016 (de memoire ; disparues sans donnees : CELG, AGN, TWX, UTX, DOW...)
U16=["AAPL","GOOGL","MSFT","XOM","BRK-B","AMZN","META","JNJ","GE","WFC","JPM","T","PG","WMT","VZ","PFE","KO",
"CVX","ORCL","MRK","PEP","DIS","HD","INTC","CMCSA","CSCO","IBM","GILD","BAC","V","C","UNH","MO","AMGN","PM",
"MDT","MA","CVS","MMM","WBA","SLB","BMY","KHC","ABBV","UPS","QCOM","LLY","SBUX","NKE","MCD","HON","BA","GS",
"USB","BIIB","SPG","COST","LOW","CAT","TXN"]
d=P.load(sorted(set(U16+["SPY"])))
print('charges',len(d)-1,'manquants',[s for s in U16 if s not in d])
pd.to_pickle(d, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'universe2016.pkl'))
cur=set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'research_universe.json')))['stocks'])
print('communs avec univers actuel',len(cur & set(U16)),'nouveaux',sorted(set(U16)-cur))
