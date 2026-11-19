from dataclasses import dataclass, field
from classes.Aerodynamics import Aerodynamics
from classes.BallisticComputer import BallisticComputer
from classes.CustomizablePreset import CustomizablePreset
from classes.Engine import Engine
from classes.Modification import Modification
from classes.NightVisionDevice import NightVisionDevice
from classes.Preset import Preset
from classes.Weapon import Weapon


@dataclass
class Vehicle:
    country: str | None = None
    operator_country: str | None = None
    identifier: str | None = None
    vehicle_type: str | None = None
    vehicle_sub_types: list[str] = field(default_factory=list)
    event: str | None = None
    release_date: str | None = None
    version: str | None = None
    era: int = 0
    arcade_br: float = 1.0
    realistic_br: float = 1.0
    realistic_ground_br: float = 1.0
    simulator_br: float = 1.0
    simulator_ground_br: float = 1.0
    value: int = 0
    req_exp: int = 0
    is_premium: bool = False
    is_pack: bool = False
    on_marketplace: bool = False
    squadron_vehicle: bool = False
    has_nation_bonus: bool = False
    ge_cost: int = 0
    crew_total_count: int = 0
    visibility: int = 0
    hull_armor: list[int] = field(default_factory=list)
    turret_armor: list[int] = field(default_factory=list)
    mass: int = 0
    train1_cost: int = 0
    train2_cost: int = 0
    train3_cost_gold: int = 0
    train3_cost_exp: int = 0
    sl_mul_arcade: float = 0.0
    sl_mul_realistic: float = 0.0
    sl_mul_simulator: float = 0.0
    exp_mul: float = 0.0
    repair_time_arcade: float = 0.0
    repair_time_realistic: float = 0.0
    repair_time_simulator: float = 0.0
    repair_time_no_crew_arcade: float = 0.0
    repair_time_no_crew_realistic: float = 0.0
    repair_time_no_crew_simulator: float = 0.0
    repair_cost_arcade: int = 0
    repair_cost_realistic: int = 0
    repair_cost_simulator: int = 0
    repair_cost_per_min_arcade: int = 0
    repair_cost_per_min_realistic: int = 0
    repair_cost_per_min_simulator: int = 0
    repair_cost_full_upgraded_arcade: int = 0
    repair_cost_full_upgraded_realistic: int = 0
    repair_cost_full_upgraded_simulator: int = 0
    required_vehicle: str | None = None
    engine: Engine | None = None
    modifications: list[Modification] = field(default_factory=list)
    ir_devices: NightVisionDevice | None = None
    thermal_devices: NightVisionDevice | None = None
    ballistic_computer: BallisticComputer | None = None
    aerodynamics: Aerodynamics | None = None
    weapons: list[Weapon] = field(default_factory=list)
    has_customizable_weapons: bool = False
    presets: list[Preset] = field(default_factory=list)
    customizable_presets: CustomizablePreset | None = None

    # Ground Combat & Tank Dynamics
    gun_depression: float | None = None
    gun_elevation: float | None = None
    turret_traverse_speed: float | None = None
    gun_elevation_speed: float | None = None
    gun_stabilizer: dict | None = None
    main_gun_ammo_capacity: int = 0
    rangefinder_type: str | None = None
    has_ess: bool = False

    # Naval Specifications
    displacement: float | None = None
    citadel_armor: list[float] = field(default_factory=list)
    main_turret_armor: list[float] = field(default_factory=list)
    minimum_crew_alive_count: int = 0
    fire_director: dict | None = None

    # Sensors & Electronics Suite
    radars: list[dict] = field(default_factory=list)
    rwr: dict | None = None
    irst: dict | None = None
    has_maw: bool = False
    has_lws: bool = False

    def to_json(self):
        return {
            "country": self.country,
            "operator_country": self.operator_country,
            "identifier": self.identifier,
            "vehicle_type": self.vehicle_type,
            "vehicle_sub_types": self.vehicle_sub_types,
            "event": self.event,
            "release_date": self.release_date,
            "version": self.version,
            "era": self.era,
            "arcade_br": self.arcade_br,
            "realistic_br": self.realistic_br,
            "realistic_ground_br": self.realistic_ground_br,
            "simulator_br": self.simulator_br,
            "simulator_ground_br": self.simulator_ground_br,
            "value": self.value,
            "req_exp": self.req_exp,
            "is_premium": self.is_premium,
            "is_pack": self.is_pack,
            "on_marketplace": self.on_marketplace,
            "squadron_vehicle": self.squadron_vehicle,
            "has_nation_bonus": self.has_nation_bonus,
            "ge_cost": self.ge_cost,
            "crew_total_count": self.crew_total_count,
            "visibility": self.visibility,
            "hull_armor": self.hull_armor,
            "turret_armor": self.turret_armor,
            "mass": self.mass,
            "train1_cost": self.train1_cost,
            "train2_cost": self.train2_cost,
            "train3_cost_gold": self.train3_cost_gold,
            "train3_cost_exp": self.train3_cost_exp,
            "sl_mul_arcade": self.sl_mul_arcade,
            "sl_mul_realistic": self.sl_mul_realistic,
            "sl_mul_simulator": self.sl_mul_simulator,
            "exp_mul": self.exp_mul,
            "repair_time_arcade": self.repair_time_arcade,
            "repair_time_realistic": self.repair_time_realistic,
            "repair_time_simulator": self.repair_time_simulator,
            "repair_time_no_crew_arcade": self.repair_time_no_crew_arcade,
            "repair_time_no_crew_realistic": self.repair_time_no_crew_realistic,
            "repair_time_no_crew_simulator": self.repair_time_no_crew_simulator,
            "repair_cost_arcade": self.repair_cost_arcade,
            "repair_cost_realistic": self.repair_cost_realistic,
            "repair_cost_simulator": self.repair_cost_simulator,
            "repair_cost_per_min_arcade": self.repair_cost_per_min_arcade,
            "repair_cost_per_min_realistic": self.repair_cost_per_min_realistic,
            "repair_cost_per_min_simulator": self.repair_cost_per_min_simulator,
            "repair_cost_full_upgraded_arcade": self.repair_cost_full_upgraded_arcade,
            "repair_cost_full_upgraded_realistic": self.repair_cost_full_upgraded_realistic,
            "repair_cost_full_upgraded_simulator": self.repair_cost_full_upgraded_simulator,
            "required_vehicle": self.required_vehicle,
            "engine": self.engine.to_json() if self.engine is not None else {},
            "modifications": [] if self.modifications is None else [i.to_json() for i in self.modifications],
            "ir_devices": self.ir_devices.to_json() if self.ir_devices is not None else {},
            "thermal_devices": self.thermal_devices.to_json() if self.thermal_devices is not None else {},
            "ballistic_computer": self.ballistic_computer.to_json() if self.ballistic_computer is not None else {},
            "aerodynamics": self.aerodynamics.to_json() if self.aerodynamics is not None else {},
            "has_customizable_weapons": self.has_customizable_weapons,
            "weapons": [] if self.weapons is None else [i.to_json() for i in self.weapons],
            "presets": [] if self.presets is None else [i.to_json() for i in self.presets],
            "customizable_presets": [] if self.customizable_presets is None else self.customizable_presets.to_json(),
            "gun_depression": self.gun_depression,
            "gun_elevation": self.gun_elevation,
            "turret_traverse_speed": self.turret_traverse_speed,
            "gun_elevation_speed": self.gun_elevation_speed,
            "gun_stabilizer": self.gun_stabilizer or {},
            "main_gun_ammo_capacity": self.main_gun_ammo_capacity,
            "rangefinder_type": self.rangefinder_type,
            "has_ess": self.has_ess,
            "displacement": self.displacement,
            "citadel_armor": self.citadel_armor,
            "main_turret_armor": self.main_turret_armor,
            "minimum_crew_alive_count": self.minimum_crew_alive_count,
            "fire_director": self.fire_director or {},
            "radars": self.radars,
            "rwr": self.rwr or {},
            "irst": self.irst or {},
            "has_maw": self.has_maw,
            "has_lws": self.has_lws
        }

    toJson = to_json
