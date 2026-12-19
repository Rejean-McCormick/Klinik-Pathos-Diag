# Configuration Klinik

`levelupdiag.config.json` fixe le profil de la livraison, les seuils, les compteurs et les empreintes. Le bloc `medikristal` est le nom historique du profil technique. Les valeurs spécifiques au nouveau produit sont sous `klinik`.

Les chemins `klinik.reference_root`, `pathos_root`, `framework_root`, `pack_root`, `archive_root` sont absolus ou relatifs à la cible choisie, pas au dossier du diagnostic. La valeur `index_relative` est relative au dossier de référence et ne peut en sortir. Celle de `corpus_bridge_root` est également relative à ce dossier. Aucun retour implicite aux anciens dossiers. Le `target_repo_root` relatif est résolu par rapport au dossier du diagnostic.

Copier `levelupdiag.config.local.example.json` en `levelupdiag.config.local.json` seulement si les locateurs diffèrent. Seuls les locateurs et `execution.max_parallel` peuvent être surchargés localement. Pour changer une version, un seuil ou un digest, faire une nouvelle livraison du profil, pas une surcharge locale.

La majorité des campagnes utilisent une base SQLite temporaire isolée et neutralisent les variables de l'application héritées. Les tests nécessitant Pathos reçoivent ses racines explicitement. Pas d'installation implicite, de mutation volontaire des sources ou de réseau déclaré. Les rapports, caches exclus et copies temporaires sont autorisés.
