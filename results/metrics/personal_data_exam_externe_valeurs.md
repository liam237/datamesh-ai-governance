# Mécanisme 4 : examen externe, valeurs réellement masquées

Généré par `python -m evaluation.analyse_external_personal_data`. Ne pas modifier à la main.

| Système | Tickets trouvés (IC 95 %) | Valeurs masquées (IC 95 %) | Valeurs qui fuient |
|---|---|---|---|
| A · expressions simples (contrat) | 9/20 (0.258, 0.658) | 9/25 (0.202, 0.555) | Kamga II, Koum 2 Paul, Aissatou, Benali, 18 rue des Manguiers, Nguyen, Haddad, 7 bd des Ecoles, +33 6 55 44 33 22, Mballa, 42 avenue des Baobabs, N'Diaye, Kim, 3 rue Pasteur, Amrani, Novak |
| B · expressions + clés de contrôle | 10/20 (0.299, 0.701) | 10/25 (0.234, 0.593) | Kamga II, Koum 2 Paul, Aissatou, Benali, 18 rue des Manguiers, Nguyen, Haddad, 7 bd des Ecoles, Mballa, 42 avenue des Baobabs, N'Diaye, Kim, 3 rue Pasteur, Amrani, Novak |
| B + C · annuaire des clients | 18/20 (0.699, 0.972) | 19/25 (0.566, 0.885) | Aissatou, Mballa, N'Diaye, Kim, Amrani, Novak |
| B + D · spaCy | 19/20 (0.764, 0.991) | 23/25 (0.75, 0.978) | Mballa, Novak |
| B + C · annuaire, filtre entreprises | 18/20 (0.699, 0.972) | 19/25 (0.566, 0.885) | Aissatou, Mballa, N'Diaye, Kim, Amrani, Novak |
| B + D · spaCy, filtres | 18/20 (0.699, 0.972) | 22/25 (0.7, 0.958) | Kamga II, Mballa, Novak |
