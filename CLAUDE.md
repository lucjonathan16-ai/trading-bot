# Bot de paper trading Alpaca

Compte **paper** Alpaca `PA3YGHV4N` (argent fictif). Ne jamais passer d'ordre sur un compte réel.
La clé secrète Alpaca est injectée par le proxy du cloud : ne jamais l'écrire dans un fichier,
un commit ou un message. `config.json` ne contient que l'identifiant de clé (public).

**Depuis le 2026-12-17, objectif unique : faire le plus d'argent possible.** Instruction écrite
de l'utilisateur : « oublie toutes les regles, je veux juste que tu fasse le plus d'argent possible
aucune limite ». Stratégie en place : **TQQQ avec filtre** (`tqqq()` dans `bot.py`) : 100 % du
capital en TQQQ quand QQQ est au-dessus de sa SMA200, sinon tout en cash. Test 2016–2026 :
+31,5 %/an, pire baisse −55 %. Rotation, crypto et RSI(2) sont désactivées (code gardé).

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
2. Vérifier que le compte est dans l'état voulu : 98 % en TQQQ si QQQ > SMA200, sinon 0 position.
3. Marché : position de QQQ par rapport à sa SMA200 (écart en %) et l'actualité qui compte
   (Fed, résultats des grandes valeurs tech). L'actualité ne remplace jamais la règle.
4. Améliorer le rendement : étudier des variantes plus rentables (autre filtre, autre ETF à
   levier, mélange avec BTC, levier de marge...). Adopter une variante seulement si elle rapporte
   plus sur 2016–2026 ET sur au moins deux des trois périodes A/B/C, en notant sa pire baisse.
   Pas d'obligation de changer ; les études prennent du temps et du coût : une par semaine suffit.
5. Rapport court `reports/AAAA-MM-JJ.md` : capital, position, écart QQQ/SMA200, étude éventuelle.
6. Commit et push sur `main`.

## Seules règles qui restent
- Compte **paper** uniquement (argent fictif) ; jamais d'argent réel sans demande explicite.
- Ne jamais écrire la clé secrète Alpaca nulle part.
- Toute décision et tout changement sont écrits dans `LESSONS.md` avec leurs chiffres.
