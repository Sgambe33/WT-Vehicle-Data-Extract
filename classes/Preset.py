import zlib
from dataclasses import dataclass, field
from classes.Weapon import Weapon


@dataclass
class Preset:
    name: str | None = None
    weapons: list[Weapon] = field(default_factory=list)

    def __str__(self):
        return f"Preset: {self.name}, {self.weapons}"

    def to_json(self):
        return {
            "name": self.name,
            "weapons": [weapon.to_json() for weapon in self.weapons]
        }

    toJson = to_json

    def __hash__(self):
        return zlib.crc32(repr(self.name).encode("utf-8"))

    def __eq__(self, other):
        if isinstance(other, Preset):
            return self.name == other.name
        return False
