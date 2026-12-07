# Idées d'amélioration

Pistes à étudier, par priorité. Procédure dans `CLAUDE.md` (pas d'obligation de changer chaque jour).
Variantes testées au total à ce jour : 4 stratégies x 3 univers (2026-12-07).

## À étudier
1. **Plus de positions** : avec le suivi de tendance, 5 positions laissent beaucoup de cash.
   Étudier 8–10 positions à risque total égal (0,3 % par trade) — nécessite l'accord de
   l'utilisateur seulement si cela dépasse les garde-fous.
2. **Univers sans biais** : tester le suivi de tendance sur une liste d'actions figée à une date
   passée (par exemple les 60 plus grosses de 2016), pour mesurer l'avantage réel.
3. **ETF d'autres marchés en tendance** : échec sur B et C ; étudier une fenêtre plus longue
   (100 ou 200 jours) ou un classement par force relative entre marchés (rotation mensuelle).
4. **Marché baissier** : que faire quand SPY < SMA200 ? Obligations, or, ou vente à découvert,
   à étudier sur les trois périodes.
5. **Réglages du suivi de tendance** : fenêtre de cassure 20/50/100, stop suiveur 2,5/3/4 ATR.
   Choisir sur A+B, confirmer sur C.
6. **Jours de résultats** : exclure un titre qui publie dans les 2 jours.
7. **Crypto** (BTC, ETH chez Alpaca) : tendance sur données quotidiennes, mêmes limites.

## Étudiées
- 2026-12-07 — **Frais dans les tests** : ajoutés (5 pb par côté). Ils effacent presque tout
  l'avantage du RSI(2). Adopté.
- 2026-12-07 — **RSI(2) vs suivi de tendance**, avec et sans filtre de régime, sur ETF, actions et
  les deux (`research.py`). R moyen par trade, actions, A/B/C : tendance +0,29/+0,17/+0,16,
  RSI(2) −0,01/+0,04/+0,02. Sur les 20 actions perdantes : tendance +0,05/+0,12/−0,02,
  RSI(2) −0,03/+0,01/−0,02. Sur ETF : aucune des deux n'est stable. **Tendance adoptée sur
  60 actions.**
- 2026-12-07 — **Filtre de régime (SPY > SMA200)** : effet faible sur A et B, meilleur sur C
  (+0,17 contre +0,16) et réduit le risque en marché baissier. Adopté.
- 2026-12-07 — **Univers élargi** de 30 à 60 actions + 40 ETF étudiés. Actions retenues.
