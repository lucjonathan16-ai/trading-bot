# Idées d'amélioration

Une idée par jour, prise en haut de la liste « À tester ». Voir la procédure dans `CLAUDE.md`.

## À tester (par ordre de priorité)
1. **Frais et glissement dans le backtest** : retirer 0,05 % par aller-retour, pour des chiffres
   honnêtes. À faire en premier, car toutes les comparaisons suivantes en dépendent.
2. **Filtre de régime** : pas de nouvel achat si SPY est sous sa moyenne 200 jours.
3. **Univers élargi** : les ~100 plus grosses capitalisations américaines au lieu de 30 titres,
   pour plus d'occasions (attention au biais des gagnants d'aujourd'hui).
4. **Entrée échelonnée** : seconde tranche si RSI(2) < 5 et que la position baisse encore.
5. **Sortie** : sortie au-dessus de la moyenne 3 jours au lieu de 5, ou au premier jour de hausse.
6. **Corrélation** : pas plus de 2 positions très liées (par exemple 3 ETF sectoriels proches).
7. **Deuxième stratégie peu corrélée** : suivi de tendance (cassure du plus haut 50 jours, stop
   suiveur), sur une part séparée du capital, pour gagner aussi quand les replis ne rebondissent pas.
8. **Jours de résultats** : exclure un titre qui publie ses résultats dans les 2 jours.
9. **Heure du passage** : comparer une entrée à la clôture et à l'ouverture suivante.

## Testées
_(aucune pour l'instant)_
