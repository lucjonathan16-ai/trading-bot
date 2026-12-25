# Idées d'amélioration

Pistes à étudier, par priorité. Procédure dans `CLAUDE.md` (pas d'obligation de changer chaque jour).
Variantes testées au total à ce jour : 87 (12 le 2026-12-07, 21 le 2026-12-08, 18 le 2026-12-09, 4 le 2026-12-10, 12 le 2026-12-11, 20 le 2026-12-14).
**Règle depuis le 2026-12-11 : une règle à date fixe se juge sur la moyenne de tous les jours possibles.**
**Règle depuis le 2026-12-08 : toute étude se juge avec `portfolio.py` (ce que le bot exécute),
en `entry="close"` depuis le 2026-12-09 (achat vers la clôture, comme le bot).**

## À étudier
- **TQQQ filtré à 15 % du capital, avec stop** : à tester avec un stop (2 ou 3 ATR, puis suiveur)
  sur A/B/C ; option intermédiaire proposée à l'utilisateur le 2026-12-25.
- **Séances courtes** : le passage de 15 h 40 manque les séances fermant à 13 h ; si une stratégie
  devient sensible au jour près, avancer le passage ces jours-là (nouvelle tâche : à proposer).
000. **En attente de l'utilisateur** : garder ou non les limites de risque dans la consigne quotidienne
   (stratégie TQQQ sans stop, poussée le 2026-12-17 par une autre session).
00. **Protection crypto entre deux passages** (audit du 2026-12-16) : le `stop_limit` (limite 3 % sous
   le stop) peut être sauté en krach éclair, et le bot ne passe pas le week-end. Pistes : (a) mesurer
   sur données horaires BTC/ETH combien de fois un tampon de 3 % aurait été traversé sans exécution ;
   (b) un passage léger le samedi et le dimanche, limité aux stops crypto (nouvelle tâche planifiée :
   à proposer à l'utilisateur, pas à créer seul).
0. **Rotation : suivre en réel** chaque rééquilibrage (titres, coûts, glissement de prix contre le test).
   Étudier ensuite : rotation sur actions + ETF ensemble ; fréquence (mensuelle vs bimensuelle) choisie
   sur A+B seulement ; place occupée par XLY jusqu'à sa sortie.
0a. **Suivi réel de la rotation hebdo** (à partir du 18/12) : glissement de prix, rotation du
   portefeuille, écart avec la simulation. Ensuite : actions + ETF dans un même classement.
0b. **Filtre anti-marché haché** (concernait la tendance, à revoir pour la rotation) : les pertes de C venaient de trimestres sans tendance. Piste :
   n'entrer que si la largeur du marché (part des 60 titres au-dessus de leur SMA50) dépasse un seuil,
   choisi sur A+B. Piste neutre : max 2 positions par secteur.
1. **Plus de positions** : avec le suivi de tendance, 5 positions laissent beaucoup de cash.
   Étudier 8–10 positions à risque total égal (0,3 % par trade) — nécessite l'accord de
   l'utilisateur seulement si cela dépasse les garde-fous.
2. **Exposition** : à 0,25 % de risque et stop 2 ATR, le bot n'est investi qu'à ≈ 40 %. Étudier le
   rendement de la rotation à exposition égale (même risque total, stop plus large ou plus de lignes)
   sans dépasser les garde-fous ; comparer à SPY à risque égal.
3. **ETF d'autres marchés en tendance** : échec sur B et C ; étudier une fenêtre plus longue
   (100 ou 200 jours) ou un classement par force relative entre marchés (rotation mensuelle).
4. **Marché baissier** : que faire quand SPY < SMA200 ? Obligations, or, ou vente à découvert,
   à étudier sur les trois périodes.
6. **Jours de résultats** : exclure un titre qui publie dans les 2 jours.
7. **Crypto** (BTC, ETH chez Alpaca) : tendance sur données quotidiennes, mêmes limites.

## Étudiées
- 2026-12-25 — **TQQQ filtré à 15 % du capital** (sans stop) : +8,1 / +6,1 / +2,3 %/an, pire baisse −10 %.
- 2026-12-18 — **TQQQ près de la SMA200** : 7 bascules et −45 % sur C malgré le filtre ; bande ±2 %
  non adoptée (C −1,7 %/an).
- 2026-12-16 — **Vérification de l'étude crypto** de l'autre session : chiffres reproduits, réglage
  moyenne 50 / suiveur 4 sur un plateau stable. Gardé.
- 2026-12-15 — **Univers figé de 2016** (59 titres) : rotation hebdo +1,8 / +2,8 / +1,5 %/an contre
  +4,8 / +3,4 / +1,2 sur l'univers actuel ; classement des stratégies inchangé. Aucun changement.
- 2026-12-14 — **Rotation hebdo vs mensuelle, avec/sans tampon** (20 variantes, moyenne sur tous les
  jours) : hebdo achat top 5 / vente hors top 10 +4,8 / +3,4 / +1,2 contre mensuel +3,9 / +1,9 / +0,2 ;
  meilleure aussi sur ETF. **Adoptée.**
- 2026-12-11 — **Jour de rééquilibrage de la rotation** (12 décalages, actions et ETF) : fin de mois =
  meilleur jour sur A et B ; moyenne actions +3,9 / +1,9 / +0,2 %/an. Gain attendu revu à la baisse,
  rotation gardée (toujours devant la tendance en moyenne).
- 2026-12-10 — **Rotation mensuelle vs tendance** (4 variantes, `rotation_study.py`) : rotation actions
  sans filtre +5,1 / +4,6 / +0,0 %/an contre +2,5 / +0,5 / −0,5 ; meilleure aussi sur ETF. **Adoptée.**
  Le filtre SPY coûte 2,4 points sur B à la rotation, sans gain sur C : retiré.
- 2026-12-09 — **Heure d'achat dans le test** : ouverture J+1 → clôture J (comme le bot). B passe de
  +4,7 à +1,1 %/an. Correction du test adoptée.
- 2026-12-09 — **Pourquoi C échoue** : 126 trades sur 49 titres, 33 % de gagnants ; pertes sur
  2025 T1, 2026 T1, 2026 T3 (marché haché). Pas de concentration IA.
- 2026-12-09 — **Grille refaite en test fidèle** (18 variantes) : meilleure sur A+B (100 / 2,5 / filtre)
  → C −1,5 % ; 17/18 perdent sur C. Aucune adoptée.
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
- 2026-12-08 — **Réglages du suivi de tendance** (cassure 20/50/100 × suiveur 2,5/3/4 × filtre
  oui/non, au niveau portefeuille) : meilleur sur A+B (50 / 2,5 / sans filtre, +6,8/+5,6 %/an) donne
  −7,3 % sur C ; 16/18 perdent sur C. Aucun adopté.
- 2026-12-08 — **Classement des candidats** (momentum fort / faible / hasard) : fort meilleur sur A+B,
  pire sur C (−5,1 % contre +2,7 % pour le hasard en moyenne). Gardé (règle A+B), risque divisé par 2.
- 2026-12-08 — **ETF au niveau portefeuille** : +0,3 / +1,8 / +2,6 %/an, positif mais faible.
