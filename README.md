# LevelUpDiag-Klinik 1.4.3

Suite indépendante de qualification d'ingénierie de **Klinik 2.9.1rc1** et des ports de lecture Pathos. Le diagnostic est installé dans `C:\mycode\Klinik\Klinik-Pathos-Diag`, à côté du dépôt audité `C:\mycode\Klinik\Klinik`. Les niveaux spécifiques actifs sont identifiés par KL. Les identifiants d'exigences MK-001 à MK-032 du contrat produit restent tels que spécifiés par le produit.

## Windows

```powershell
cd C:\mycode\Klinik\Klinik-Pathos-Diag
& "..\Runtime\Scripts\python.exe" -B .\levelupdiag.py --target ..\Klinik run baseline
# Campagne complète, une fois les références locales et leurs preuves configurées :
& "..\Runtime\Scripts\python.exe" -B .\levelupdiag.py --target ..\Klinik run release --jobs 3
```

Double-clic sur RUN_LEVELUPDIAG_UI.bat pour l'interface. Aucun téléchargement, installation de dépendance, lancement de Docker ou service externe par la suite. L'interpréteur indépendant, Node.js, Git et les dépendances verrouillées doivent être présents. Les contrôles nécessitant des preuves externes sont BLOCKED si elles manquent.

| Campagne | Portée |
|---|---|
| baseline | Intégrité du diagnostic, inventaire, sécurité, candidat et contrats |
| software | Tests produit, syntaxe, runtime, épisode, migrations et Konstellation |
| corpus | Ponts natifs et rapprochement Pathos / index et projection |
| delivery | Logiciel, packaging, provenance et déploiement statique |
| release / deep | Tous les niveaux actifs et couverture logicielle minimale 90 % |

Les résultats sont écrits dans .levelupdiag/runs sous la cible. Pour une archive du candidat courant, utiliser run_klinik_zip.py. Les locateurs et nouveaux pins natifs sont expliqués dans [la configuration](docs/CONFIG_REFERENCE.md). Voir [profil](docs/KLINIK_2_9_PROFILE.md), [architecture](docs/ARCHITECTURE.md) et [validation](SUITE_VALIDATION.md).

Pas d'autorisation clinique, réglementaire, de performances, de PostgreSQL réel ou de publication.

See [campaign results](docs/RESULT_MODEL.md) for the current pointer and compatibility view.
