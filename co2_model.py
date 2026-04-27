"""
co2_model.py
------------
EPA-based CO₂ estimation from search distance reduction.

Methodology follows Al-Khafajiy et al. (2020):
  1. Calculate total distance saved during the parking search phase
  2. Convert distance to fuel volume (25 mpg average efficiency)
  3. Convert fuel volume to CO₂ mass (EPA: 8.89 kg CO₂/gallon)

This provides a conservative lower-bound — it excludes idling emissions,
brake/tyre particulate emissions, and lifecycle infrastructure carbon
(see Biswas et al. 2022 for full lifecycle accounting).

Usage:
  python co2_model.py
"""

EPA_CO2_PER_GALLON  = 8.89   # kg CO₂ per gallon of petrol (EPA conversion factor)
AVG_MPG             = 25     # average vehicle fuel efficiency (miles per gallon)
CRUISE_SPEED_KMH    = 15.0   # typical parking lot cruising speed (km/h)
ACADEMIC_WEEKDAYS   = 150    # Keele University 30-week academic year


def estimate_co2_savings(fcfs_distance_km, abm_distance_km):
    """
    Estimate CO₂ saved per day from reduced search distance.

    Parameters
    ----------
    fcfs_distance_km : float
        Total search distance under FCFS baseline (km).
    abm_distance_km : float
        Total search distance under agent-based system (km).

    Returns
    -------
    float
        CO₂ saved in kg/day.  Returns 0.0 if abm >= fcfs.
    """
    saved_km = fcfs_distance_km - abm_distance_km
    if saved_km <= 0:
        return 0.0

    saved_miles      = saved_km * 0.621371
    gallons_saved    = saved_miles / AVG_MPG
    co2_saved_kg     = gallons_saved * EPA_CO2_PER_GALLON
    return co2_saved_kg   # ~54 kg/day


def estimate_co2_from_time(fcfs_mean_seconds, abm_mean_seconds, n_vehicles):
    """
    Estimate CO₂ saved from reduction in search time
    (used when distance is not directly available).

    Assumes CRUISE_SPEED_KMH cruising speed during search.
    """
    saved_per_vehicle_s = fcfs_mean_seconds - abm_mean_seconds
    if saved_per_vehicle_s <= 0:
        return 0.0

    cruise_ms         = CRUISE_SPEED_KMH * 1000 / 3600          # m/s
    total_saved_m     = saved_per_vehicle_s * cruise_ms * n_vehicles
    total_saved_km    = total_saved_m / 1000
    return estimate_co2_savings(total_saved_km + total_saved_km, total_saved_km)


def annual_co2_saving(daily_kg, weekdays=ACADEMIC_WEEKDAYS):
    """Convert daily CO₂ saving to annual (tonnes)."""
    return (daily_kg * weekdays) / 1000


def co2_report(fcfs_mean_s, abm_mean_s, n_vehicles=1000):
    """Print a formatted CO₂ estimation report."""
    saved_s    = fcfs_mean_s - abm_mean_s
    cruise_ms  = CRUISE_SPEED_KMH * 1000 / 3600
    dist_saved = saved_s * cruise_ms * n_vehicles / 1000  # km
    daily      = estimate_co2_savings(dist_saved * 2, dist_saved)
    annual     = annual_co2_saving(daily)

    print('=' * 52)
    print('  CO₂ ESTIMATION REPORT (EPA Method)')
    print('=' * 52)
    print(f'  FCFS mean search time    : {fcfs_mean_s:.1f} s')
    print(f'  Agent mean search time   : {abm_mean_s:.1f} s')
    print(f'  Time saved per vehicle   : {saved_s:.1f} s')
    print(f'  Cruising speed           : {CRUISE_SPEED_KMH} km/h')
    print(f'  Vehicles per day         : {n_vehicles}')
    print(f'  EPA factor               : {EPA_CO2_PER_GALLON} kg CO₂/gallon')
    print(f'  Avg fuel efficiency      : {AVG_MPG} mpg')
    print(f'  Daily CO₂ saving         : ≈{daily:.1f} kg')
    print(f'  Annual CO₂ saving        : ≈{annual:.1f} tonnes')
    print(f'  (over {ACADEMIC_WEEKDAYS} academic weekdays)')
    print('=' * 52)
    return daily, annual


if __name__ == '__main__':
    # Paper reported values: FCFS=182s, Agent=124s
    co2_report(fcfs_mean_s=182.0, abm_mean_s=124.0, n_vehicles=1000)
