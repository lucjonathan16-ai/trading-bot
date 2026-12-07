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
