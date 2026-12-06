# Mécanisme 8 : démonstrations du lignage

Généré par `python -m evaluation.demonstrate_lineage`. Ne pas modifier à la main.

- Événements OpenLineage produits : 4 ; conformes au schéma officiel 2-0-2 : oui.

## 1. Expliquer un chiffre

**CA Maison FR 2025-09**

- Valeur publiée : 83 208.24 € ; recalculée depuis le lignage : 83 208.24 € (identiques).
- 292 ventes retenues ; 0 lignes écartées en quarantaine (aucune) ; corrections appliquées : devise_selon_pays : 1.

**CA Maison FR 2025-01**

- Valeur publiée : 91 604.54 € ; recalculée depuis le lignage : 91 604.54 € (identiques).
- 428 ventes retenues ; 8 lignes écartées en quarantaine (requis:client_id|q-client-manquant : 3, requis:montant|q-montant-manquant : 2, q-vente-positive : 2, q-canal-valide : 1) ; corrections appliquées : devise_selon_pays : 2, montant_valeur_absolue : 1.

## 2. Analyse d'impact

- Si `ventes.transactions.montant` change : `finance.ca_mensuel.ca_eur`.
- Si `ventes.transactions.devise` change : `finance.ca_mensuel.ca_eur`.
- Si `ventes.transactions.canal` change : aucun indicateur Finance touché.
- Si `service_client.clients_interne.segment` change : `finance.clients_actifs.segment`.
- Si `service_client.clients_interne.email` change : aucun indicateur Finance touché.

## 3. Preuve de minimisation

- 5 colonnes personnelles vérifiées ; chemins sans masquage vers la Finance : 0.
- Contre-épreuve (e-mail ajouté par erreur à la requête de minimisation) : repéré : service_client.clients_interne.email → service_client.clients_finance.email.

## 4. Couverture

- 10 colonnes du reporting sur 10 reliées à une source (100%).
