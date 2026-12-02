import zlib
from dataclasses import dataclass, field
from classes.Ammo import Ammo


@dataclass
class Weapon:
    name: str | None = None
    weapon_type: str | None = None
    count: int = 1
    ammos: list[Ammo] = field(default_factory=list)

    def __str__(self):
        return f"Weapon: {self.name}, {self.weapon_type}, {self.count},\n" + "\n".join([f"\t{str(i)}" for i in self.ammos])

    def to_json(self):
        return {
            "name": self.name,
            "weapon_type": self.weapon_type,
            "count": self.count,
            "ammos": [i.to_json() for i in self.ammos]
        }

    toJson = to_json

    def __hash__(self):
        return zlib.crc32(repr((self.name, self.weapon_type)).encode("utf-8"))

    def __eq__(self, other):
        if isinstance(other, Weapon):
            return self.name == other.name and self.weapon_type == other.weapon_type
        return False
