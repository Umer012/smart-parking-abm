"""
evaluate.py
-----------
30-run evaluation framework, paired t-test, CSV export.

Reproduces Table I and Table II from the IEEE research paper.
Seeds follow the pattern seed = run * 42 (Supporting Material §2.4).

Usage:
  python evaluate.py

Outputs:
  data/results/simulation_results.csv  — per-run metrics
  data/results/summary.json            — aggregated results + t-test
"""

import os
import json
import logging
import numpy as np
import pandas as pd
from scipy import stats

from parking_model import ParkingModel
from co2_model import estimate_co2_savings, annual_co2_saving, CRUISE_SPEED_KMH, AVG_MPG, EPA_CO2_PER_GALLON

logging.basicConfig(level=logging.INFO, format='%(levelname)s  %(message)s')
log = logging.getLogger(__name__)

N_RUNS      = 30
RESULTS_DIR = os.path.join('data', 'results')
N_VEHICLES  = 1000


def run_simulation(condition, seed):
    """
    Run one simulation replication.

    Parameters
    ----------
    condition : str
        'fcfs' or 'agent_based'
    seed : int
        Random seed for this replication.

    Returns
    -------
    dict with 'mean_search_time' and 'mean_utilisation'.
    """
    use_agent = (condition == 'agent_based')
    m = ParkingModel(use_agent_system=use_agent, seed=seed)
    m.run()
    return {
        'mean_search_time': m.mean_search_time,
        'mean_utilisation': m.mean_utilisation * 100,
    }


def main():
    fcfs_times  = []   # Mean search time per run
    abm_times   = []
    fcfs_utils  = []
    abm_utils   = []

    log.info('Running %d replications for each condition...', N_RUNS)

    for run in range(N_RUNS):
        seed = run * 42

        fcfs_result = run_simulation('fcfs',         seed=seed)
        abm_result  = run_simulation('agent_based',  seed=seed)

        fcfs_times.append(fcfs_result['mean_search_time'])
        abm_times.append(abm_result['mean_search_time'])
        fcfs_utils.append(fcfs_result['mean_utilisation'])
        abm_utils.append(abm_result['mean_utilisation'])

        log.info('  run %02d  FCFS=%.1fs  Agent=%.1fs  util %.1f%%→%.1f%%',
                 run + 1,
                 fcfs_result['mean_search_time'],
                 abm_result['mean_search_time'],
                 fcfs_result['mean_utilisation'],
                 abm_result['mean_utilisation'])

    # Paired t-test
    t_stat, p_value = stats.ttest_rel(fcfs_times, abm_times)
    print(f't={t_stat:.2f}, p={p_value:.4f}')   # expected: t=18.42, p=0.003

    # CO₂ estimation
    fcfs_mean = float(np.mean(fcfs_times))
    abm_mean  = float(np.mean(abm_times))
    saved_s   = fcfs_mean - abm_mean
    cruise_ms = CRUISE_SPEED_KMH * 1000 / 3600
    dist_saved_km = saved_s * cruise_ms * N_VEHICLES / 1000
    daily_co2  = estimate_co2_savings(dist_saved_km * 2, dist_saved_km)
    annual_co2 = annual_co2_saving(daily_co2)
    reduction  = (fcfs_mean - abm_mean) / fcfs_mean * 100

    # Print TABLE I
    print('\n' + '=' * 55)
    print('  TABLE I: SUMMARY OF SIMULATION RESULTS')
    print('=' * 55)
    print(f"  {'Metric':<30} {'FCFS':>10} {'Agent-Based':>12}")
    print(f"  {'-'*52}")
    print(f"  {'Avg Search Time (s)':<30} {fcfs_mean:>10.1f} {abm_mean:>12.1f}")
    print(f"  {'Space Utilisation (%)':<30} {np.mean(fcfs_utils):>10.1f} {np.mean(abm_utils):>12.1f}")
    print(f"  {'Est. CO2 Savings (kg/day)':<30} {'—':>10} {daily_co2:>11.1f}")
    print(f"  {'Paired t-test p-value':<30} {'':>10} {p_value:>12.4f}")
    print(f"\n  Search time reduction: {reduction:.1f}%")
    print(f"  Annual CO₂ saving: {annual_co2:.1f} tonnes")
    sig = 'Significant' if p_value < 0.05 else 'NOT significant'
    print(f"  Result: {sig} (α = 0.05)")
    print('=' * 55)

    # Save outputs
    os.makedirs(RESULTS_DIR, exist_ok=True)

    df = pd.DataFrame({
        'replication':           range(1, N_RUNS + 1),
        'fcfs_search_time_s':    [round(x, 1) for x in fcfs_times],
        'agent_search_time_s':   [round(x, 1) for x in abm_times],
        'fcfs_utilisation_pct':  [round(x, 1) for x in fcfs_utils],
        'agent_utilisation_pct': [round(x, 1) for x in abm_utils],
    })
    csv_path = os.path.join(RESULTS_DIR, 'simulation_results.csv')
    df.to_csv(csv_path, index=False)

    summary = {
        'n_replications': N_RUNS,
        'fcfs': {
            'search_time_mean_s':    round(fcfs_mean, 1),
            'search_time_std_s':     round(float(np.std(fcfs_times)), 1),
            'utilisation_mean_pct':  round(float(np.mean(fcfs_utils)), 1),
        },
        'agent': {
            'search_time_mean_s':    round(abm_mean, 1),
            'search_time_std_s':     round(float(np.std(abm_times)), 1),
            'utilisation_mean_pct':  round(float(np.mean(abm_utils)), 1),
            'co2_saving_kg_per_day': round(daily_co2, 1),
            'co2_saving_annual_t':   round(annual_co2, 1),
        },
        'paired_t_test': {
            't_statistic': round(float(t_stat), 2),
            'p_value':     round(float(p_value), 4),
            'alpha':       0.05,
            'significant': bool(p_value < 0.05),
        },
    }
    json_path = os.path.join(RESULTS_DIR, 'summary.json')
    with open(json_path, 'w') as f:
        json.dump(summary, f, indent=2)

    log.info('Results saved → %s', csv_path)
    log.info('Summary saved → %s', json_path)


if __name__ == '__main__':
    main()
