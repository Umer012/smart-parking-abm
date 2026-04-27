# An Agent-Based Approach to Intelligent Car Parking Management and Data Analytics for Sustainability

**Umer Javed | B01037917 | COM748 MSc Research Project | Ulster University**  
**Supervisor: Nasir Iqbal**

---

## Abstract

Urban parking search adds up to 30% of local traffic congestion and produces millions of tonnes of CO₂ emissions every year. This project proposes and evaluates an agent-based parking management system specific to the Keele University campus using the Mesa framework in Python. Three cooperating agents — a Manager Agent for proximity-based allocation, Space Agents for real-time bay monitoring, and Vehicle Agents to simulate driver behaviour — are compared against a first-come-first-served (FCFS) baseline.

### Results (Table I)

| Metric | FCFS | Agent-Based |
|---|---|---|
| Avg. Search Time (s) | 182 | **124** |
| Space Utilisation (%) | 63 | **84** |
| Est. CO₂ Savings (kg/day) | — | **≈ 54** |
| Paired t-test (p-value) | | **0.003** |

**32% search time reduction, statistically significant (p = 0.003, α = 0.05)**

---

## Key Files

| File | Description |
|---|---|
| `parking_model.py` | Mesa Model class — simulation loop, agent initialisation, DataCollector config |
| `agents.py` | ManagerAgent, SpaceAgent, VehicleAgent class definitions with allocation logic |
| `preprocess.py` | Timestamp standardisation, campus calibration, data cleaning pipeline |
| `co2_model.py` | EPA-based CO₂ estimation from search distance reduction |
| `evaluate.py` | 30-run evaluation framework, paired t-test, CSV export |
| `dashboard.py` | Streamlit app — KPI cards, charts, statistical output panels |
| `notebooks/eda.ipynb` | Exploratory data analysis of the 3 Kaggle datasets |
| `notebooks/sensitivity.ipynb` | Sensitivity analysis (±20% vehicle agents) |
| `notebooks/figures.ipynb` | Figure generation for IEEE research paper |

---

## Datasets

Three Kaggle proxy datasets (no Keele-specific IoT data available):

| Dataset | Records | Timestamp Format | Source |
|---|---|---|---|
| PKLot Parking Occupancy | 695,899 | DD/MM/YYYY HH:MM | [Kaggle](https://www.kaggle.com/datasets/blanderbuss/parking-lot-dataset) |
| CNRPark+EXT Occupancy | 144,965 | ISO 8601 | [Kaggle](https://www.kaggle.com/datasets/ddsshubham/cnrpark-ext) |
| Smart Parking Sensor Data | 49,120 | Unix epoch | [Kaggle](https://www.kaggle.com/datasets/suwesh/iot-based-smart-parking-system-dataset) |

---

## Installation

```bash
git clone https://github.com/Umer012/smart-parking-abm.git
cd smart-parking-abm
pip install -r requirements.txt
```

## Usage

```bash
# 1. Preprocess datasets (place Kaggle CSVs in data/raw/ first)
python preprocess.py

# 2. Run 30-replication evaluation
python evaluate.py

# 3. Launch Streamlit dashboard
streamlit run dashboard.py

# 4. Run notebooks
jupyter notebook notebooks/
```

---

## Tools

| Tool | Version | Purpose |
|---|---|---|
| Python | 3.11 | Primary language |
| Mesa | 2.1 | ABM framework |
| pandas / NumPy | 2.1 / 1.26 | Data processing |
| scipy | 1.11 | Paired t-test |
| Matplotlib / Seaborn | 3.8 / 0.13 | Paper figures |
| Streamlit | 1.29 | Interactive dashboard |
| Jupyter Notebook | 7.0 | EDA and analysis |

---

## CO₂ Methodology

EPA conversion factor: **8.89 kg CO₂/gallon** (Al-Khafajiy et al. 2020).  
Fuel efficiency: 25 mpg. Cruising speed: 15 km/h.  
Annual: 150 academic weekdays (30-week Keele year).  
Conservative lower bound — excludes idling and lifecycle infrastructure carbon.

## Statistical Testing

Paired t-test (`scipy.stats.ttest_rel`), 30 replications, α = 0.05.  
Seed pattern: `seed = run * 42` (ter Hofstede et al. 2023).
