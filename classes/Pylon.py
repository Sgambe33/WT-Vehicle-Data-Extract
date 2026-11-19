from dataclasses import dataclass, field
from classes.Weapon import Weapon


@dataclass
class Pylon:
    index: int = 1
    used_for_disbalance: bool = True
    selectable_weapons: list[Weapon] = field(default_factory=list)

    def __str__(self):
        return f"Pylon: {self.index}, {self.used_for_disbalance}, {self.selectable_weapons}"

    def to_json(self):
        return {
            "index": self.index,
            "used_for_disbalance": self.used_for_disbalance,
            "selectable_weapons": [weapon.to_json() for weapon in self.selectable_weapons]
        }

    toJson = to_json
