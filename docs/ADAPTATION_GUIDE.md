# Évolution du profil LevelUpDiag-Klinik

Conserver le moteur et les schémas LevelUpDiag, ainsi que les identifiants techniques du produit. Réinventorier toute nouvelle version avant d'ajuster la configuration signée. Les locateurs locaux peuvent être configurés séparément, mais pas les seuils, versions, hashes ni validateurs obligatoires. Une nouvelle version du profil implique des tests et la régénération de suite-manifest.json. Un échec, manque ou skip obligatoire ne donne pas un PASS.

Utiliser de préférence les validateurs canoniques du produit (reconciliation, source manifests) et réserver les vérifications indépendantes aux limites de preuve, au runtime et aux invariants. Ne jamais déclencher de générateur sur la cible; copier les membres du manifeste dans un espace temporaire extérieur. Ne jamais produire de donnée patient. Les dossiers privés et le retrait de l'ancien projet restent des décisions du propriétaire.

L'ancien profil MediKristal et les preuves datées sont conservés comme historique; ils ne sont plus des profils actifs.
