# Industrial Dashboard – Supervision d'une ligne de production (Industrie 4.0)

Tableau de bord web interactif qui supervise 5 machines d'une ligne de production : production, TRS (OEE), température, énergie, taux de défauts, et **détection automatique d'anomalies** par machine learning.

## Fonctionnalités

| Module | Fichier | Rôle |
|---|---|---|
| Simulateur | `src/simulator.py` | Génère des données réalistes pour 5 machines (CNC-01, CNC-02, PRESS-01, WELD-01, ROBOT-01) sur 3 équipes (matin, après-midi, nuit), avec anomalies injectées. Calcule le TRS quotidien (disponibilité × performance × qualité) |
| Analyse | `src/analyzer.py` | Détection d'anomalies multivariées (Isolation Forest) sur température, vitesse, taux de défauts et énergie ; score de santé glissant par machine ; KPI globaux |
| Tableau de bord | `src/dashboard.py` | Application Dash : filtres par machine, période et équipe ; cartes KPI ; jauge TRS ; carte thermique des températures ; défauts ; anomalies ; score de santé ; énergie ; radar par équipe ; tableau des alertes |
| Export | `src/export_data.py` | Export Excel (`exports/industrial_data.xlsx`) pour Power BI |

## Indicateurs suivis

| KPI | Description |
|---|---|
| Production totale | Nombre de pièces produites |
| TRS / OEE | Disponibilité × Performance × Qualité, par machine et par jour |
| Taux de défauts / taux de qualité | Pourcentage moyen de pièces défectueuses |
| Arrêts | Heures d'arrêt cumulées |
| Énergie | Consommation totale en kWh |
| Alertes | Nombre d'anomalies détectées |

## Technologies

| Outil | Usage |
|---|---|
| Python, pandas, NumPy | Données et calculs |
| scikit-learn | Isolation Forest, standardisation |
| Dash, Plotly, Dash Bootstrap Components | Interface web et graphiques |
| openpyxl | Export Excel (Power BI) |

## Installation

1. Cloner le dépôt :
   ```bash
   git clone https://github.com/mhandibrahim6-del/industrial-dashboard.git
   cd industrial-dashboard
   ```
2. Installer les dépendances :
   ```bash
   pip install -r requirements.txt
   ```
3. Lancer le tableau de bord :
   ```bash
   python src/dashboard.py
   ```
4. Ouvrir `http://127.0.0.1:8050`.
5. (Optionnel) Générer l'export Excel pour Power BI :
   ```bash
   python src/export_data.py
   ```

Les données sont simulées. Le dossier `data/` contient des exemples (`production_data.csv`, `oee_data.csv`).

## Auteur

Brahim MAHANDI – élève ingénieur, Génie des Systèmes Industriels, option Mécatronique, EHEIM Oujda
