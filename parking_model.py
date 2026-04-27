"""
parking_model.py
----------------
Mesa Model class — simulation loop, agent initialisation, DataCollector config.

Keele University campus parameters:
  ~2,000 parking bays, 08:00–18:00 weekday enforcement, 1,000 daily vehicles.
  Permit split: 60% student, 30% staff, 10% visitor.
  Time resolution: 1 step = 1 minute.
"""

import random
import numpy as np
from mesa import Model
from mesa.time import RandomActivation
from mesa.datacollection import DataCollector

from agents import SpaceAgent, VehicleAgent, ManagerAgent

# Keele campus defaults — calibrated from public campus occupancy reports
DEFAULT_CONFIG = {
    'n_bays':             2000,
    'grid_width':         50,
    'grid_height':        40,
    'enforcement_start':  8,    # 08:00
    'enforcement_end':    18,   # 18:00
    'steps_per_hour':     60,   # 1 step = 1 minute
    'n_vehicles':         1000,
    'mean_park_duration': 240,  # steps = 4 hours
    'std_park_duration':  60,
    'permit_split': {
        'student': 0.60,
        'staff':   0.30,
        'visitor': 0.10,
    },
    'seed': 42,
}


class ParkingModel(Model):
    """
    Agent-based parking model for the Keele University campus.

    Parameters
    ----------
    use_agent_system : bool
        True  → ManagerAgent proximity allocation.
        False → FCFS baseline (sequential scan).
    config : dict, optional
        Override DEFAULT_CONFIG values.
    seed : int, optional
        Random seed for reproducibility (ter Hofstede et al. 2023).
    """

    def __init__(self, use_agent_system=True, config=None, seed=None):
        super().__init__()
        cfg = {**DEFAULT_CONFIG, **(config or {})}
        if seed is not None:
            cfg['seed'] = seed
        random.seed(cfg['seed'])
        np.random.seed(cfg['seed'])

        self.cfg              = cfg
        self.use_agent_system = use_agent_system
        self.schedule         = RandomActivation(self)
        self._search_times    = []    # seconds — one entry per parked vehicle
        self._uid             = 0
        self.pending_vehicles = []    # vehicles requesting allocation this step

        # ── ManagerAgent ──────────────────────────────────────────────
        self.manager = ManagerAgent(self._next_id(), self)
        self.schedule.add(self.manager)

        # ── SpaceAgents (parking bays) ────────────────────────────────
        permit_labels = list(cfg['permit_split'].keys())
        counts = [int(cfg['n_bays'] * cfg['permit_split'][k]) for k in permit_labels]
        counts[0] += cfg['n_bays'] - sum(counts)   # absorb rounding remainder

        permit_pool = []
        for label, count in zip(permit_labels, counts):
            permit_pool.extend([label] * count)
        random.shuffle(permit_pool)

        for i in range(cfg['n_bays']):
            pos = (
                random.randint(0, cfg['grid_width']  - 1),
                random.randint(0, cfg['grid_height'] - 1),
            )
            bay = SpaceAgent(self._next_id(), self,
                             pos=pos, permit_category=permit_pool[i])
            self.schedule.add(bay)
            self.manager.register_space(bay)

        # ── VehicleAgents ─────────────────────────────────────────────
        total_steps = (cfg['enforcement_end'] - cfg['enforcement_start']) * cfg['steps_per_hour']
        for _ in range(cfg['n_vehicles']):
            arrival  = random.randint(0, total_steps - 1)
            duration = max(1, int(np.random.normal(cfg['mean_park_duration'],
                                                    cfg['std_park_duration'])))
            # Vehicles enter from the campus perimeter
            if random.random() < 0.5:
                pos = (random.randint(0, cfg['grid_width'] - 1),
                       random.choice([0, cfg['grid_height'] - 1]))
            else:
                pos = (random.choice([0, cfg['grid_width'] - 1]),
                       random.randint(0, cfg['grid_height'] - 1))

            permit = random.choices(
                permit_labels,
                weights=[cfg['permit_split'][k] for k in permit_labels]
            )[0]

            vehicle = VehicleAgent(
                self._next_id(), self,
                arrival_step=arrival,
                parking_duration=duration,
                pos=pos,
                permit_category=permit,
                use_agent_system=use_agent_system,
                speed=random.uniform(0.8, 1.2),
            )
            self.schedule.add(vehicle)

        # ── DataCollector ─────────────────────────────────────────────
        self.datacollector = DataCollector(
            model_reporters={
                'Utilisation': self._utilisation,
                'ParkedCount': lambda m: sum(
                    1 for a in m.schedule.agents
                    if isinstance(a, VehicleAgent) and a.state == VehicleAgent.PARKED
                ),
            }
        )

    # ------------------------------------------------------------------
    def _next_id(self):
        uid = self._uid
        self._uid += 1
        return uid

    def record_search_time(self, search_time_steps):
        """Called by VehicleAgent/ManagerAgent when a vehicle parks."""
        # search_time is already in distance/speed units ≈ seconds
        self._search_times.append(float(search_time_steps) * (3600 / self.cfg['steps_per_hour']))

    def _utilisation(self):
        bays = [a for a in self.schedule.agents if isinstance(a, SpaceAgent)]
        if not bays:
            return 0.0
        return sum(1 for b in bays if b.status == 'occupied') / len(bays)

    # ------------------------------------------------------------------
    def step(self):
        self.pending_vehicles = []
        self.datacollector.collect(self)
        self.schedule.step()

    def run(self, steps=None):
        """Run the full enforcement period (or *steps* steps)."""
        total = steps or (
            (self.cfg['enforcement_end'] - self.cfg['enforcement_start'])
            * self.cfg['steps_per_hour']
        )
        for _ in range(total):
            self.step()

    # ------------------------------------------------------------------
    @property
    def mean_search_time(self):
        """Mean search time in seconds across all vehicles that parked."""
        return float(np.mean(self._search_times)) if self._search_times else 0.0

    @property
    def mean_utilisation(self):
        df = self.datacollector.get_model_vars_dataframe()
        return float(df['Utilisation'].mean()) if not df.empty else 0.0
