from dataclasses import dataclass, asdict


@dataclass
class Aerodynamics:
    length: float = 0.0
    wingspan: float = 0.0
    wing_area: float = 0.0
    empty_weight: int = 0
    max_takeoff_weight: int = 0
    max_altitude: int = 0
    turn_time: int = 0
    runway_length_required: int = 0
    max_speed_at_altitude: int = 0

    def __str__(self):
        return (f"Aerodynamics: {self.length} m, {self.wingspan} m, {self.wing_area} m^2, "
                f"{self.empty_weight} kg, {self.max_takeoff_weight} kg, {self.max_altitude} m, "
                f"{self.turn_time} s, {self.runway_length_required} m, {self.max_speed_at_altitude} km/h")

    def to_json(self):
        return asdict(self)

    toJson = to_json
