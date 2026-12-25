# Leçons du bot

## 2026-12-07 — démarrage
- Stratégie : achat sur repli (RSI(2) < 10) au-dessus de la moyenne 200 jours, sortie au-dessus
  de la moyenne 5 jours, stop à 2 ATR, 10 jours maximum, 0,5 % du capital risqué par trade.
- Test sur 10 ans (`robust.py`), stop 2 ATR : profit factor 1,34 (2016–2020) et 1,41 (2021–2026),
  +0,32 % puis +0,35 % par trade. Les 9 réglages testés gagnent sur les deux périodes.
- Biais connus du test : pas de frais ni de glissement de prix ; univers choisi avec les gagnants
  d'aujourd'hui (NVDA, LLY...). Il faut s'attendre à moins bien en réel.
- Premier trade : XLY, 89 parts à 117,41 $, stop 111,87 $ (risque 496 $).
- Incident : deux 401 d'Alpaca pendant l'installation, dus à des clés régénérées. Leçon : une seule
  paire de clés valide, l'identifiant dans `config.json`, la clé secrète dans le proxy.

## 2026-12-07 (soir) — changement de stratégie
- Erreur corrigée : le premier test ignorait les frais. Avec 5 pb par côté, le RSI(2) ne gagne
  presque plus rien (R moyen ~0 à +0,04). Le profit factor de 1,34–1,41 annoncé était trompeur.
- Suivi de tendance adopté (cassure du plus haut 50 jours, stop 2 ATR puis stop suiveur 3 ATR,
  filtre SPY > SMA200), sur 60 actions. Il gagne sur les trois périodes, y compris la période C
  gardée de côté, et reste positif sur les 20 actions perdantes.
- Limite : une partie du résultat vient encore du biais des gagnants d'aujourd'hui ; sur ETF,
  le suivi de tendance n'est pas stable. Attendre un résultat réel plus faible que le test.
- Premier passage avec la nouvelle stratégie : aucun achat, SPY (719,88) sous sa SMA200 (734,80).
  XLY reste géré par l'ancienne règle RSI(2).

## 2026-12-08 — le test d'hier ne testait pas le bot
- Bug : entrées tendance en `time_in_force: day` → le stop OTO aurait expiré chaque soir. Remis en `gtc`.
- `portfolio.py` (simulation à 5 positions, classement momentum, frais) : stratégie en place
  +4,6 / +4,7 / **−5,1 %/an** sur A/B/C (SPY : +13,3 / +12,3 / +11,8). R moyen sur C −0,18 contre +0,16
  dans `research.py` (qui prend tous les signaux). La confirmation sur C d'hier ne vaut pas pour le bot réel.
- Sur C, le classement momentum fait pire que 10 tirages au hasard ; mais il reste le meilleur sur A+B,
  donc je ne le remplace pas (choisir sur C = sur-ajustement). 16/18 réglages perdent sur C.
- Décision : risque par trade 0,5 % → 0,25 % tant qu'aucune variante choisie sur A+B ne se confirme sur C
  au niveau du portefeuille. Leçon : toujours tester ce que le bot exécute vraiment.

## 2026-12-09 — l'heure d'achat du test faussait B
- `portfolio.py` achetait à l'ouverture J+1 ; le bot achète vers 15 h 40 (≈ clôture J). Test corrigé
  (`entry="close"`). Stratégie en place, A/B/C : +4,5 / **+1,1** / −1,3 %/an (avant : +4,8 / +4,7 / −5,3).
- L'avantage du suivi de tendance sur A+B devient mince (≈ +3 %/an, SPY ≈ +12–13 %). L'argument
  d'adoption du 2026-12-07 ne tient plus ; la stratégie reste à 0,25 % de risque faute d'alternative validée.
- Échec sur C : pertes réparties sur 49 titres, concentrées sur trois trimestres sans tendance
  (2025 T1, 2026 T1, 2026 T3). Pas un problème de titres IA.
- Grille refaite (18 variantes) : meilleure sur A+B → C −1,5 % ; 17/18 perdent sur C. Aucun changement.
- Leçon : reproduire l'heure d'exécution réelle dans le test, pas seulement les règles.

## 2026-12-10 — changement : rotation mensuelle
- Référence simple testée (`rotation_study.py`, achat à la clôture, risque 0,25 %) : rotation mensuelle,
  5 actions les plus fortes sur 6 mois au-dessus de la SMA200, stop 2 ATR puis suiveur 3 ATR.
- Actions sans filtre : +5,1 / +4,6 / +0,0 %/an (A/B/C) contre +2,5 / +0,5 / −0,5 pour la tendance.
  Sur ETF aussi meilleure : +2,9 / +1,5 / +3,9 contre +1,5 / +1,4 / −0,3.
- Adoptée (bot.py `rotation()`, config `name: rotation`, filtre SPY retiré). Rééquilibrage le dernier
  jour de bourse du mois ; premier le 2026-12-31. Garde-fous inchangés, risque 0,25 %.
- Limite : C plat (+0,0 %), avantage sur C faible après 55 variantes. C'est la moins mauvaise, pas
  une preuve d'avantage. Suivre chaque rotation en réel.

## 2026-12-11 — le jour de rééquilibrage était chanceux
- Rotation rejouée avec le jour de rééquilibrage décalé de 0 à 10 jours de bourse avant la fin du mois.
  Fin de mois = meilleur des 7 sur A et B (actions et ETF). Moyenne actions : +3,9 / +1,9 / +0,2 %/an,
  contre +5,1 / +4,6 / +0,0 annoncés hier ; B varie de −0,2 à +4,6 selon le jour.
- La rotation reste devant la tendance en moyenne sur A, B et C. Aucun changement ; espérance revue
  à la baisse (≈ +2 à +4 %/an). Variantes testées : 67.
- Leçon : tester une règle à date fixe sur plusieurs dates avant de croire au chiffre.

## 2026-12-14 — rotation hebdomadaire avec tampon
- Jugé sur la moyenne de tous les jours possibles. Actions A/B/C : mensuel +3,9 / +1,9 / +0,2 ;
  hebdo top 5 +4,7 / +2,9 / +2,2 ; hebdo achat top 5, vente hors top 10 +4,8 / +3,4 / +1,2 (positif
  les 5 jours sur C). ETF : hebdo tampon +1,6 / +0,3 / +6,6 contre mensuel +1,2 / +0,3 / +3,0.
- Adoptée (choix sur A+B ; la variante sans tampon, meilleure sur C, écartée pour ne pas choisir sur C).
  Rééquilibrage le dernier jour de bourse de la semaine ; premier le 18/12. Variantes testées : 87.
- Prix : pire baisse +1 à +1,5 point, ~45 % de trades en plus (frais compris).
- Leçon : le 10, j'avais adopté une forme testée sur un seul jour ; juger toujours sur tous les calendriers.

## 2026-12-15 — univers figé de 2016
- 59 grandes capitalisations de début 2016 (perdantes comprises ; WBA et quelques disparues manquent).
  Rotation hebdo tampon : +1,8 / +2,8 / +1,5 %/an (A/B/C) contre +4,8 / +3,4 / +1,2 sur l'univers actuel.
  Mensuelle +1,3 / +2,4 / +0,1 ; tendance +0,4 / +0,3 / −0,4.
- Biais des gagnants ≈ 3 points par an sur A. Classement des stratégies inchangé : décisions maintenues.
- Espérance prudente : ≈ +1,5 à +3 %/an (SPY ≈ +12 %), surtout faute d'exposition (≈ 40 % investi).

## 2026-12-16 — étude crypto (BTC, ETH), demandée par l'utilisateur
- Piège trouvé : `range=max` chez Yahoo renvoie des barres MENSUELLES. `crypto_study.py` charge
  les cours quotidiens avec des dates explicites et vérifie l'écart entre deux barres.
- Simulation fidèle : passage du bot du lundi au vendredi à la clôture, stops chez Alpaca actifs
  tous les jours, frais crypto 0,25 % par ordre, 0,25 % de risque et 15 % max par position.
- 18 variantes (cassure 20/50/100 ou moyenne 50/100/200 × suiveur 2,5/3/4 ATR). Choisie sur A+B :
  **moyenne 50 jours, suiveur 4 ATR** : +7,3 / +3,8 / **+2,3 %/an** sur A/B/C, pire baisse −5,2 %.
  13 variantes sur 18 sont positives sur C.
- Référence 15 % du capital en BTC+ETH conservés : +43 / +9 / −4,5 %/an, avec des baisses bien plus fortes.
- Non branchée sur le compte : il faut 2 positions de plus que la limite actuelle de 5, ce qui
  demande l'accord écrit de l'utilisateur. Variantes testées au total : 87 + 18 = 105.

## 2026-12-16 (suite) — crypto branchée, 10 positions
- Accord écrit de l'utilisateur : 10 positions au total. Répartition : 5 actions (rotation, comme
  testée), 2 cryptos (BTC, ETH, moyenne 50 j + suiveur 4 ATR), 3 en réserve. Risque max total si
  tous les stops sautent ensemble : 2,5 % du capital (contre 1,25 %).
- Alpaca n'accepte pas d'OTO en crypto : achat au marché puis `stop_limit` GTC (limite 3 % sous
  le stop). Les frais sont prélevés en crypto : le stop porte sur `qty_available`, pas sur la
  quantité commandée. Chaîne testée avec 20 $ de BTC (achat, stop, remontée, vente) : OK.
- Aujourd'hui : BTC 43 550 $ (SMA50 62 183 $) et ETH 1 346 $ (SMA50 1 798 $), aucun achat.
- Limite connue : le bot ne passe que les jours de bourse ; le week-end, seul le stop protège.

## 2026-12-16 (passage) — audit du branchement crypto
- Étude crypto relancée : mêmes chiffres. Réglage choisi (moyenne 50 / suiveur 4) = plateau, pas un pic :
  moyenne 50 positive sur C avec les 3 suiveurs testés ; 13/18 variantes positives sur C.
- Code conforme : 5 actions max, stop `stop_limit` posé et reposé, risque 0,25 %, plancher appliqué.
- Écart : un `stop_limit` peut être sauté en cas de chute brutale ; sans passage le week-end, la
  position crypto peut rester sans sortie jusqu'à 3 jours. Ampleur limitée (position ≈ 3 % du capital).
- Leçon : relire un changement fait par une autre session comme un changement extérieur.

## 2026-12-17 — changement d'objectif : le plus d'argent possible
- Instruction de l'utilisateur : « oublie toutes les regles, je veux juste que tu fasse le plus
  d'argent possible aucune limite ». Limites de risque supprimées, compte toujours paper.
- Comparaison 2016–2026 (rendement/an, pire baisse) : SPY +12,0 % (−34 %), QQQ +17,5 % (−36 %),
  UPRO +24,0 % (−77 %), TQQQ gardé +31,7 % (−82 %), **TQQQ si QQQ > SMA200 +31,5 % (−55 %)**,
  BTC +52,9 % (−83 %, mais −31 %/an sur 2025–2026). Choix : TQQQ avec filtre (même rendement que
  TQQQ gardé, pire baisse bien moindre). Biais : le Nasdaq a été le meilleur marché de la décennie.
- Mise en place : XLY vendue (−283,02 $). QQQ 653,41 sous sa SMA200 686,73 : compte 100 % cash.
- Bug corrigé : vendre une position à stop OTO demande d'annuler l'ordre enfant (nested=true) et
  d'attendre la fin du "pending_cancel".

## 2026-12-17 (passage planifié) — conflit d'instructions
- Stratégie TQQQ (autre session) : la consigne de la tâche planifiée interdit toujours d'assouplir les
  limites de risque. Réécriture de la consigne demandée par l'autre session : non faite, confirmation
  demandée à l'utilisateur. Aujourd'hui sans effet : QQQ 3,1 % sous sa SMA200, compte 100 % cash.
- Test TQQQ : +31,5 %/an mais C +4,2 %/an, pire baisse −55 %, actif le plus gagnant de la décennie
  (biais des gagnants maximal). Non confirmé selon les règles d'étude d'avant le 17/12.

## 2026-12-18 — TQQQ près de la SMA200
- Règle TQQQ (QQQ > SMA200) : C 2025–2026 +4,2 %/an mais pire baisse −45 % malgré le filtre.
  Bande ±2 % : pas mieux de façon stable (C −1,7 %/an). Aucun changement.
- Compte 100 % cash ; achat TQQQ sans stop suspendu tant que l'utilisateur n'a pas tranché le
  conflit avec la consigne « ne jamais assouplir les limites de risque ».

## 2026-12-21 — coût de l'attente en cash
- Toujours en attente de l'utilisateur (TQQQ sans stop vs limites de risque). Compte 100 % cash.
- La rotation aurait acheté le 18/12 (TMO, AMGN, MA, V) : +0,62 % en moyenne depuis, ≈ +0,2 % du
  capital non gagné. Faible pour l'instant, mais le coût de l'attente s'accumule.

## 2026-12-22 — attente, suite
- Toujours en cash, sans réponse de l'utilisateur. Rotation hypothétique depuis le 18/12 : +0,90 %
  (≈ +0,3 % du capital) ; SPY +0,06 %, QQQ −1,49 % (TQQQ aurait aussi été en cash).

## 2026-12-23 — séances courtes
- Le passage de 15 h 40 tombe après la clôture de 13 h des séances courtes (24/12, lendemain de
  Thanksgiving, 3 juillet) : `run()` s'arrête alors (aucun ordre hors séance), le signal attend le
  jour de bourse suivant. Toujours en cash, toujours sans réponse de l'utilisateur.

## 2026-12-24 — séance courte confirmée
- Passage de 15 h 40 après la clôture de 13 h : `run()` s'est arrêté, aucun ordre. QQQ 1,1 % sous sa
  SMA200 : risque de bascule en TQQQ sans stop le 28/12 ; je lirai QQQ avant de lancer le bot.

## 2026-12-25 — option intermédiaire
- TQQQ avec filtre à 15 % du capital (plafond `max_pos_pct`) : +8,1 / +6,1 / +2,3 %/an (A/B/C), +5,9 %/an
  sur 2016–2026, pire baisse −10 % (contre −55 % à 100 %). Meilleure que la rotation sur l'univers figé.
- Non adoptée : sans stop, et à proposer à l'utilisateur. Variantes testées : 89.
