# Projet 10 - Recherche Operationnelle : Développement interne ou externalisation de composants logiciels

Projet académique réalisé dans le cadre du module Recherche Opérationnelle à l’ENSAM Casablanca, filière IAGI S1, année universitaire 2026–2027.

## Équipe

- Yassine Atif
- Abdelillah Ettaouil
- Ismail Hardoumi
- Abdellah Akka

## Description du modèle

Le projet étudie une décision Make-or-Buy : affecter les demandes de 10 composants logiciels aux 5 ateliers internes ou à la sous-traitance. Le modèle comprend 40 variables (30 variables de production interne `x_ij` et 10 variables de sous-traitance `s_i`) et 41 contraintes hors contraintes de non-négativité.

La résolution utilise PuLP avec le solveur CBC.

## Arborescence

```text
data.py        données du modèle
modele.py      construction, résolution et analyses de sensibilité
crise_IA.py    scénarios de baisse de capacité de l’équipe IA
main.py        exécution principale et exports
tests/         tests de non-régression unittest
requirements.txt
results/       fichiers générés
```

## Prérequis

- Python 3.12.3 (version validée dans l’environnement Cloud)
- Les versions figées dans `requirements.txt` :
  - `pulp==2.9.0`
  - `numpy==2.3.5`
  - `pandas==2.3.3`
  - `openpyxl==3.1.5`

## Installation et exécution

```bash
python -m pip install -r requirements.txt
python main.py
```

La suite de non-régression peut être exécutée avec :

```bash
python -m unittest discover -s tests -v
```

## Résultats générés

Les fichiers suivants sont écrits dans `results/` et ne sont pas suivis par Git :

| Fichier | Contenu |
|---|---|
| `resultats_projet10.xlsx` | plan de production, charge des ateliers et prix d’ombre |
| `plan_production.csv` | plan de production au format CSV |
| `resultats.txt` | synthèse du scénario nominal |
| `resultats_q4.txt` | résultats de la crise capacité IA -15 % |
| `resultats_q5.txt` | résultats de la sensibilité du coût de sous-traitance |

## Résultats de référence

| Scénario | Coût optimal Z* | Sous-traitance |
|---|---:|---:|
| Nominal | 68 501,39 € | 0 unité |
| Crise IA -15 % | 68 645,04 € | 0 unité |
| Sensibilité Q5 | Décision inchangée avec hausse ST +10 % | Seuil autour de -3,95 % |
