# Mécanisme 8 : démonstrations du lignage (jeu conception)

Généré par `python -m evaluation.demonstrate_lineage --jeu conception`. Ne pas modifier à la main.

- Événements OpenLineage produits : 4 ; conformes au schéma officiel 2-0-2 : oui.

## 1. Expliquer un chiffre

**CA Maison FR 2025-09**

- Valeur publiée : 83 208.24 € ; recalculée depuis le lignage : 83 208.24 € (identiques).
- 292 ventes retenues ; 0 lignes écartées en quarantaine (aucune) ; corrections appliquées : devise_selon_pays : 1.

**CA Alimentation FR 2025-01**

- Valeur publiée : 34 295.82 € ; recalculée depuis le lignage : 34 295.82 € (identiques).
- 448 ventes retenues ; 8 lignes écartées en quarantaine (q-magasin-horaires : 3, q-canal-valide : 2, q-vente-positive : 2, requis:client_id|q-client-manquant : 1) ; corrections appliquées : montant_valeur_absolue : 2.

## 2. Analyse d'impact

Deux niveaux : la valeur d'un indicateur est recalculée à partir de la colonne (dépendance directe), ou seules les lignes retenues peuvent changer (une valeur fautive envoie la ligne en quarantaine, ou elle sert de filtre ou de jointure).

- Si `ventes.transactions.montant` change : valeurs recalculées : `finance.ca_mensuel.ca_eur` ; lignes retenues seulement : `finance.clients_actifs`, `finance.taux_remboursement`.
- Si `ventes.transactions.devise` change : valeurs recalculées : `finance.ca_mensuel.ca_eur` ; lignes retenues seulement : `finance.clients_actifs`, `finance.taux_remboursement`.
- Si `ventes.transactions.canal` change : valeurs recalculées : aucune ; lignes retenues seulement : `finance.ca_mensuel`, `finance.clients_actifs`, `finance.taux_remboursement`.
- Si `service_client.clients_interne.segment` change : valeurs recalculées : `finance.clients_actifs.segment` ; lignes retenues seulement : aucun autre.
- Si `service_client.clients_interne.email` change : valeurs recalculées : aucune ; lignes retenues seulement : aucun autre.

## 3. Preuve de minimisation

- 5 colonnes personnelles vérifiées ; chemins sans masquage vers la Finance : 0.
- Contre-épreuve (e-mail ajouté par erreur à la requête de minimisation) : repéré : service_client.clients_interne.email → service_client.clients_finance.email.

## 4. Couverture

- 10 colonnes du reporting sur 10 reliées à une source (100%).
