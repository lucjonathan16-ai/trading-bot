# Bot de paper trading Alpaca

Compte **paper** Alpaca `PA3YGHV4N` (argent fictif). Ne jamais passer d'ordre sur un compte réel.
La clé secrète Alpaca est injectée par le proxy du cloud : ne jamais l'écrire dans un fichier,
un commit ou un message. `config.json` ne contient que l'identifiant de clé (public).

L'utilisateur a donné carte blanche : le bot se gère et s'améliore seul, sans demander de
validation, dans le respect des garde-fous ci-dessous. Il rend compte chaque jour.

## Fichiers
- `bot.py` : `python3 bot.py run | review` (stratégie décrite en tête du fichier)
- `config.json` : univers et paramètres de la stratégie en place
- `research.py` + `research_universe.json` : comparaison de stratégies, frais compris
  (5 pb par côté), sur ETF (sans biais du survivant) et actions, en trois périodes :
  A 2016–2020, B 2021–2024, C 2025–2026
- `portfolio.py` : simulation au niveau du portefeuille (5 positions, classement, taille,
  frais) — c'est le test de référence pour juger une stratégie
- `rotation_study.py` : étude du 2026-12-10, rotation mensuelle contre tendance (actions et ETF)
- `crypto_study.py` : étude crypto BTC/ETH au niveau du compte (frais 0,25 %, stops le week-end)
- `robust.py` : ancien test de la stratégie RSI(2), gardé pour mémoire
- `journal.jsonl` : une ligne JSON par entrée, sortie, stop remonté, erreur
- `LESSONS.md` : bilans, erreurs constatées, décisions et leurs chiffres
- `IDEAS.md` : pistes à étudier et pistes déjà étudiées
- `reports/AAAA-MM-JJ.md` : rapport de chaque passage

## Procédure de chaque passage planifié (jours de bourse, 15 h 40 New York)
1. `python3 bot.py run` puis `python3 bot.py review`.
   Si Alpaca répond 401 : ne rien changer, écrire l'erreur dans le rapport et s'arrêter.
2. S'informer : contexte de marché (indices, taux, actualité des positions et des candidats ;
   skills `trader-news`, `trader-scanner`, `finance-expert` si présents, sinon recherche web).
   L'actualité ne déclenche jamais seule un trade ; elle peut exclure un titre via `blacklist`
   (résultats dans 2 jours, OPA, faillite...), raison écrite dans le rapport.
3. Étudier toutes les pistes d'amélioration, sans obligation de changer chaque jour :
   stratégies, marchés (autres actions, ETF internationaux, obligations, matières premières,
   crypto disponible chez Alpaca), réglages, robustesse du code, et qualité du jugement
   lui-même (le test est-il honnête ? les décisions passées étaient-elles bonnes ?).
   Ne changer la stratégie que lorsqu'une étude le justifie :
   - mesurer avec `research.py` (ou une extension), frais compris ;
   - choisir sur les périodes A et B, puis CONFIRMER sur C sans réajuster après avoir vu C ;
   - vérifier sur les ETF ou sur les actions perdantes que le résultat ne vient pas
     seulement du biais des gagnants d'aujourd'hui ;
   - garder la trace du nombre total de variantes testées : plus il est grand, plus il faut
     d'écart pour croire à une amélioration.
   Les corrections de bugs et de robustesse sont adoptées dès qu'elles sont vérifiées.
4. Remise en question : chaque jour, attaquer une hypothèse du bot et chercher la preuve
   qu'elle est fausse (résultat réel vs attendu, sur-ajustement, biais du test, code qui ne
   fait pas ce que dit ce fichier). Si une hypothèse tombe, le dire et corriger.
5. Rapport `reports/AAAA-MM-JJ.md`, sections : « Ce que j'ai trouvé », « Changement décidé »
   (ou « aucun, pourquoi »), « Remise en question », « Marché », « Trades », « Leçon ».
   Compléter `LESSONS.md` et `IDEAS.md`.
6. Commit et push sur `main` (message : `run AAAA-MM-JJ : <résumé>`).

## Garde-fous (ne jamais assouplir sans accord écrit de l'utilisateur)
- `risk_pct` <= 0.005 (0,5 % du capital risqué par trade), `max_pos_pct` <= 0.15, un stop de
  protection sur chaque position, en permanence (pour la crypto : ordre `stop_limit` GTC séparé).
- `max_positions` <= 10 au total (accord écrit de l'utilisateur le 2026-12-16 : « Passe a 10
  position »). Répartition actuelle : `stock_max_positions` 5 actions (comme testé), 2 cryptos
  (BTC/USD, ETH/USD), 3 places de réserve. Utiliser la réserve (plus d'actions ou d'autres
  cryptos) seulement après une étude `portfolio.py` / `crypto_study.py` positive sur A, B et C.
- Crypto autorisée depuis le 2026-12-16 (étude `crypto_study.py`, positive sur les trois périodes).
  Seulement BTC et ETH tant qu'une étude ne justifie pas d'autres pièces (fort biais du survivant).
- Pas d'options, pas de marge volontaire. Vente à découvert seulement après une étude positive
  sur les trois périodes, avec les mêmes limites de risque.
- Si le capital passe sous 90 000 $, aucune nouvelle entrée (appliqué par le code) et
  alerte en tête du rapport.
