# Bot de paper trading Alpaca

Compte **paper** Alpaca `PA3YGHV4N` (argent fictif). Ne jamais passer d'ordre sur un compte réel.
La clé secrète Alpaca est injectée par le proxy du cloud : ne jamais l'écrire dans un fichier,
un commit ou un message. `config.json` ne contient que l'identifiant de clé (public).

## Fichiers
- `bot.py` : `python3 bot.py run | review | backtest`
- `config.json` : univers et paramètres de la stratégie
- `robust.py` : test de robustesse sur 10 ans, deux périodes, plusieurs réglages
- `journal.jsonl` : une ligne JSON par entrée/sortie (écrit par `bot.py`)
- `LESSONS.md` : bilans quotidiens, erreurs constatées, changements décidés
- `reports/AAAA-MM-JJ.md` : rapport de chaque passage

## Procédure de chaque passage planifié (jours de bourse, 15 h 40 New York)
1. `python3 bot.py run` puis `python3 bot.py review`.
   Si Alpaca répond 401 : ne rien changer, écrire l'erreur dans le rapport et s'arrêter.
2. Écrire `reports/AAAA-MM-JJ.md` : capital, positions, ordres passés, sorties et leur raison.
3. Relire `LESSONS.md` et les trades clôturés. Ajouter une entrée datée dans `LESSONS.md` :
   ce qui a marché, ce qui a raté, et pourquoi (signal faux, stop trop serré, marché baissier...).
4. Le vendredi seulement, lancer `python3 robust.py`. Une modification de stratégie n'est
   adoptée que si elle est meilleure sur LES DEUX périodes, et pas seulement sur une.
   Noter la décision et les chiffres dans `LESSONS.md`.
5. Commit et push sur `main` (message : `run AAAA-MM-JJ`).

## Garde-fous (ne jamais assouplir sans accord écrit de l'utilisateur)
- `risk_pct` <= 0.005 (0,5 % du capital risqué par trade), `max_positions` <= 5,
  `max_pos_pct` <= 0.15, un stop de protection sur chaque achat.
- Pas de vente à découvert, pas d'options, pas de crypto, pas de marge volontaire.
- Si le capital passe sous 90 000 $, arrêter les nouvelles entrées et le signaler en tête du rapport.
