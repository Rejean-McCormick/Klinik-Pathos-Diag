# Profil Klinik 2.9.0rc1 — LevelUpDiag 1.4.0

## Cible figée

- Produit Klinik, package Python `medikristal`, version applicative `2.9.0rc1`, Python 3.12+.
- API v1 0.2.0 : 80 opérations, 107 définitions de schéma, 12 exemples, 32 exigences, 33 chapitres.
- Épisode v2 2.4.0 (version effectivement déclarée dans episodes.py), intake 1.5.0.
- 180 tests Python attendus mesurés lors de la campagne Windows du propriétaire; 6 tests JS visuels; 302 vérifications documentaires du candidat. Le seuil historique de 90 % de couverture est inchangé; une collecte incomplète ou un test ignoré bloque la qualification.
- Le manifeste du candidat, l'index, la projection, les 5 couples engagement / snapshot natif et le reçu d'exercice sont épinglés dans la configuration du diagnostic.

## Niveaux

| Niveau | Contrôle |
|---|---|
| N00–N06 | Autodiagnostic, contexte, inventaire, hygiène, outillage, validateurs déclarés et sécurité |
| MK10–MK40 | Identité, contrats, runtime, épisode unifié, migrations SQLite |
| MK45 | Reçus des cinq ponts, hashes des artefacts préparés et canoniques, états et qualifications, génération épinglée |
| MK50–MK80 | Packaging/wheel, reproductibilité, revendications et 90 % de couverture, déploiement statique |
| KL12 | Contrôle indépendant de la source et de la SBOM, avant exécution du code cible |
| KL15 | Runtime indépendant et versions directes exactes du lock |
| KL36 | Test comportemental indépendant de Konstellation et six tests JS de projection visuelle |
| KL46 | Exécution fraîche du validateur de rapprochement canonique (56 sources, six communes, 1 526 958 occurrences) |
| KL47 | TestClient isolé : Studio natif, projection/ponts, atelier Pathos, sans inférence sur référence ni donnée patient |
| KL90 | Journal de copie et hashes d'archives, fsck des historiques Git imbriqués |

Les identifiants MK restent stables pour la continuité des rapports. Les sources externes sont lues dans ReferenceData et les releases Pathos existantes, jamais réimportées. Le cadre ne certifie pas les preuves anciennes, l'origine scientifique des paramètres, ni une identité clinique admise. L'absence de wheel et de provenance complète reste signalée; ne pas abaisser les exigences pour obtenir un PASS. Le scope complet de Hospital Ops n'est pas qualifié par ce profil; les locateurs et données privées historiques nécessitent une revue séparée avant retrait.

## Mise à jour 1.4.1 — profil 2.9.1rc1

Candidat épinglé, 205 tests attendus, seuil global 90 % inchangé. MK50 vérifie
également tous les fichiers Python/JSON de la roue. Les deux attestations
historiques incomplètes exigent les ZIP originaux exacts; aucune modification
du manifeste à partir d'une attestation locale. MK70 conserve les nombres et
numéros de lignes manquantes par module. KL90 inventorie Hospital Ops sans
autoriser sa suppression ni sa migration. Les valeurs 1.4.0 ci-dessus sont
historiques.
