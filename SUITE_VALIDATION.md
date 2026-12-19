# Validation du portage Klinik 1.4.0

Le profil a été adapté sur le candidat réellement livré et la sortie de la campagne Windows qui a compté 180 tests Python et six tests visuels. Ces nombres ne remplacent pas une nouvelle qualification indépendante.

Les contrôles de l'archive source, la cohérence du manifeste/SBOM, les contrats, les assets et la reproduction ont été exécutés ici sur la source consolidée. L'ensemble de la campagne dépend aussi du poste du propriétaire : Python verrouillé, 56 fichiers et releases Pathos, cinq gros workspaces natifs, archives locales et outils externes. Ces artefacts ne figurent pas dans le ZIP du diagnostic.

MK50 a détecté un wheel absent et deux descripteurs historiques de snapshot dont le nombre de membres manque. Ces exigences sont conservées. La couverture de 90 % doit être re-mesurée; aucun résultat historique n'est revendiqué pour le produit consolidé. Le portage ne modifie pas le candidat.

Les résultats détaillés et le nombre d'autotests exécutés sont dans `docs/PORTAGE_OBSERVATION.json`. L'historique original est séparé dans `docs/HISTORICAL_SUITE_VALIDATION_1_3.md`. Pas de qualification clinique ou d'autorisation de retrait.

## 1.4.1 — contrôle de préparation

41 autotests de la suite (38 + 3), reproduction indépendante MK60 et
contrôle d'une roue de test locale réussis dans l'environnement de préparation.
La roue finale est construite sur le poste propriétaire avec le backend de
build épinglé. Les 205 tests produit, le seuil de couverture et la réconciliation
des archives originales sont à requalifier sur Windows.

## 1.4.2 — Pytest 9 / subtests
La campagne Windows 20261218T021304Z-8a132559 a donne 205 tests passes,
39 sous-tests passes, zero echec/erreur/skip, et 244 entrees JUnit.
N05 1.4.1 a rejete a tort le total JUnit. La nouvelle version distingue
les 205 parents du total JUnit en conciliant le resume terminal et le XML.
N05 et MK70 utilisent la meme fonction et le seuil 90 % demeure inchange.
Le produit et son manifeste source ne sont pas modifies.
