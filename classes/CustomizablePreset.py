from dataclasses import dataclass, field
from classes.Pylon import Pylon


@dataclass
class CustomizablePreset:
    max_load: int = 0
    max_load_left_wing: int = 0
    max_load_right_wing: int = 0
    max_disbalance: int = 0
    pylons: list[Pylon] = field(default_factory=list)

    def __str__(self):
        return f"Custom preset: {self.max_load}, {self.max_load_left_wing}, {self.max_load_right_wing}, {self.max_disbalance}, {self.pylons}"

    def to_json(self):
        return {
            "max_load": self.max_load,
            "max_load_left_wing": self.max_load_left_wing,
            "max_load_right_wing": self.max_load_right_wing,
            "max_disbalance": self.max_disbalance,
            "pylons": [pylon.to_json() for pylon in self.pylons]
        }

    toJson = to_json
