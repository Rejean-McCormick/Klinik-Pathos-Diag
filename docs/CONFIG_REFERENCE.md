# Configuration Klinik

Le bloc `application` contient le profil fixe : versions, seuils et inventaires. Le bloc `klinik` contient les locateurs et empreintes source. Les valeurs de `reference_root`, `pathos_root`, `framework_root` et `pack_root` sont absolues ou relatives au dépôt cible (pas au diagnostic). `medical_relative`, `index_relative`, `fixture_relative` et `application.corpus_bridge_root` sont relatifs à la racine de référence et ne peuvent en sortir. Les valeurs par défaut des locateurs médicaux et synthétiques sont proposées, non observées dans les données locales.

Créer au besoin `levelupdiag.config.local.json` à partir de l'exemple, sans écraser une configuration existante. Les locateurs et max_parallel peuvent être ajustés. Les versions, seuils, épinglages source et validateurs obligatoires ne peuvent pas être affaiblis.

Le pin `klinik.pinned_fixture_receipt_sha256` est initialement nul faute de reçu courant fourni. Renseigner seulement un SHA-256 validé indépendamment pour `derived/klinik/receipt.json`. Le lanceur Studio et le niveau KL47 exigent ce pin. Le lanceur Pathos est indépendant de ce reçu.

De même `application.expected_bridge_receipts` doit contenir les cinq sources (cim-11, dpd, hpo, orphadata, rxnorm), chacune avec `commitment` (sha256: suivi de 64 caractères hexadécimaux minuscules) et `snapshot_sha256` (64 caractères hexadécimaux minuscules). Les vérifier indépendamment avant de les renseigner; ne pas copier un hash du fichier qu'on cherche à valider simplement pour rendre un test vert. KL45 reste BLOCKED sans ces pins.

Une fois les paramètres de preuve renseignés, le diagnostic vérifie les fichiers et leurs empreintes en lecture seule. Aucun renommage de données, aucune reconstruction de corpus et aucune modification du runtime n'est déclenché.
