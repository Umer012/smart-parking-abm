"""
agents.py
---------
ManagerAgent, SpaceAgent, VehicleAgent class definitions with allocation logic.

Three cooperating agent types following the hybrid architecture pattern
recommended by Wooldridge (2009). Inter-agent communication follows a
simplified FIPA-ACL request/inform/agree pattern (see Supporting Material §1.1).

  ManagerAgent  – supervisory; receives vehicle requests and allocates the
                  nearest available bay using a proximity-based heuristic
  SpaceAgent    – one per bay (~2,000); tracks occupancy and notifies Manager
  VehicleAgent  – simulates driver behaviour: arrive, search, park, depart
"""

from mesa import Agent


class ManagerAgent(Agent):
    """
    Supervisory agent. Maintains a global occupancy map and allocates
    the nearest available bay to incoming vehicles.
    """

    def __init__(self, uid, model):
        super().__init__(uid, model)
        self.space_agents = []   # registered SpaceAgent references
        self._bay_map = {}       # bay_id -> SpaceAgent

    def register_space(self, space_agent):
        """Called once per SpaceAgent during model initialisation."""
        self.space_agents.append(space_agent)
        self._bay_map[space_agent.unique_id] = space_agent

    def notify_available(self, space_agent):
        """Called by SpaceAgent when a bay is vacated."""
        pass  # bay_map stays current via SpaceAgent.status

    def distance(self, pos_a, pos_b):
        """Euclidean distance between two (x, y) positions."""
        return ((pos_a[0] - pos_b[0]) ** 2 + (pos_a[1] - pos_b[1]) ** 2) ** 0.5

    def step(self):
        for vehicle in self.model.pending_vehicles:
            free_bays = [s for s in self.space_agents if s.status == 'free']
            if free_bays:
                nearest = min(free_bays,
                              key=lambda b: self.distance(vehicle.pos, b.pos))
                nearest.status = 'occupied'
                vehicle.allocated_bay = nearest
                vehicle.search_time = self.distance(
                    vehicle.pos, nearest.pos) / vehicle.speed
                vehicle.state = VehicleAgent.PARKED
                vehicle.parked_since = self.model.schedule.steps
                self.model.record_search_time(vehicle.search_time)
        self.model.pending_vehicles.clear()


class SpaceAgent(Agent):
    """
    Represents a single parking bay. Passive — state is updated by
    VehicleAgent departure and ManagerAgent allocation.
    """

    def __init__(self, uid, model, pos, permit_category='student'):
        super().__init__(uid, model)
        self.pos = pos
        self.permit_category = permit_category
        self.status = 'free'   # 'free' or 'occupied'

    def release(self):
        """Called when the occupying vehicle departs."""
        self.status = 'free'
        self.model.manager.notify_available(self)

    def step(self):
        pass  # reactive only


class VehicleAgent(Agent):
    """
    Simulates one vehicle/driver.

    Agent-based mode: submits a request to ManagerAgent which allocates
    the nearest free bay (proximity heuristic).
    FCFS baseline: scans bays sequentially until one is free.
    """

    WAITING   = 'waiting'
    SEARCHING = 'searching'
    PARKED    = 'parked'
    DEPARTED  = 'departed'

    def __init__(self, uid, model, arrival_step, parking_duration,
                 pos, permit_category='student',
                 use_agent_system=True, speed=1.0):
        super().__init__(uid, model)
        self.arrival_step     = arrival_step
        self.parking_duration = parking_duration
        self.pos              = pos
        self.permit_category  = permit_category
        self.use_agent_system = use_agent_system
        self.speed            = speed

        self.state         = self.WAITING
        self.search_time   = 0.0
        self.allocated_bay = None
        self.parked_since  = None

    def step(self):
        tick = self.model.schedule.steps

        if self.state == self.WAITING:
            if tick >= self.arrival_step:
                self.state = self.SEARCHING

        elif self.state == self.SEARCHING:
            if self.use_agent_system:
                # Submit request to ManagerAgent (processed in manager.step())
                self.model.pending_vehicles.append(self)
            else:
                self._fcfs_search(tick)

        elif self.state == self.PARKED:
            if tick >= self.parked_since + self.parking_duration:
                self._depart()

    def _fcfs_search(self, tick):
        """Sequential scan — first available matching bay wins (FCFS baseline)."""
        for bay in self.model.manager.space_agents:
            if bay.status == 'free' and bay.permit_category == self.permit_category:
                bay.status = 'occupied'
                self.allocated_bay = bay
                self.search_time = self.model.manager.distance(self.pos, bay.pos) / self.speed
                self.parked_since = tick
                self.state = self.PARKED
                self.model.record_search_time(self.search_time)
                return

    def _depart(self):
        if self.allocated_bay is not None:
            self.allocated_bay.release()
        self.state = self.DEPARTED
