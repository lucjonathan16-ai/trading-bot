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
4. S'informer : contexte de marché du jour (indices, taux, actualité qui touche les positions
   et les candidats ; skills `trader-news`, `trader-scanner`, `finance-expert` si présents,
   sinon recherche web). Résumer en 5 lignes max dans le rapport. L'actualité ne déclenche
   jamais seule un trade : elle peut seulement exclure un titre (résultats dans 2 jours,
   faillite, OPA...) via `blacklist`, avec la raison écrite dans le rapport.
5. Améliorer le bot, UNE amélioration par jour, prise en haut de `IDEAS.md` (ou une idée née
   des leçons du jour, ajoutée à `IDEAS.md` d'abord) :
   a. Coder l'idée derrière un paramètre de `config.json` (désactivée par défaut).
   b. La tester avec `robust.py` (10 ans, deux périodes) contre la version actuelle.
   c. Adopter seulement si elle améliore le profit factor ET le gain moyen sur LES DEUX
      périodes sans réduire le nombre de trades de plus de moitié. Sinon la rejeter.
   d. Dans tous les cas : déplacer l'idée dans la section « Testées » de `IDEAS.md` avec les
      chiffres avant/après et la décision. Une idée rejetée n'est pas retestée telle quelle.
   Les améliorations de robustesse du code (bug, erreur réseau, donnée manquante) sont
   adoptées dès qu'elles sont vérifiées.
6. Le vendredi : relancer `python3 robust.py` sur la config en place et comparer à la semaine
   précédente ; comparer aussi le résultat réel du compte au résultat attendu du test.
   e. Chercher soi-même au moins UNE idée nouvelle chaque jour, née de ses propres observations
      (pertes du jour, trades ratés, comportement du marché, faiblesse du code ou du test) et
      l'ajouter à `IDEAS.md` à la bonne priorité.
   Tout se fait sans demander de validation à l'utilisateur, dans le respect des garde-fous.
   f. Remise en question : jouer l'avocat du diable contre soi-même. Chaque jour, choisir une
      hypothèse du bot et chercher activement la preuve qu'elle est fausse : la stratégie
      a-t-elle encore un avantage (résultat réel vs attendu) ? La dernière amélioration
      adoptée est-elle du sur-ajustement (combien d'idées testées au total : plus on en teste,
      plus une victoire peut être due au hasard) ? Le test lui-même est-il biaisé ? Le code
      fait-il vraiment ce que dit ce fichier ? Si une hypothèse tombe, le dire et corriger.
7. Rapport du jour `reports/AAAA-MM-JJ.md`, sections obligatoires :
   « Remise en question » (l'hypothèse attaquée, la preuve trouvée, la conclusion), puis
   « Ce que j'ai trouvé » (la ou les idées nouvelles et l'observation qui les a fait naître) et
   « Amélioration du jour » (ce qui a été testé, chiffres, adopté ou rejeté et pourquoi).
8. Commit et push sur `main` (message : `run AAAA-MM-JJ : <amélioration du jour>`).

## Garde-fous (ne jamais assouplir sans accord écrit de l'utilisateur)
- `risk_pct` <= 0.005 (0,5 % du capital risqué par trade), `max_positions` <= 5,
  `max_pos_pct` <= 0.15, un stop de protection sur chaque achat.
- Pas de vente à découvert, pas d'options, pas de crypto, pas de marge volontaire.
- Si le capital passe sous 90 000 $, arrêter les nouvelles entrées et le signaler en tête du rapport.
