import zlib
from dataclasses import dataclass, asdict


@dataclass
class Modification:
    name: str | None = None
    tier: int = 0
    repair_coeff: float = 0.0
    value: int = 0
    req_exp: int = 0
    ge_cost: int = 0
    required_modification: str | None = None
    mod_class: str | None = None
    icon: str | None = None
    add_br: float = 0

    def __str__(self):
        return f"Modification: {self.name}, {self.tier}, {self.repair_coeff}, {self.value}, {self.req_exp}, {self.ge_cost}, {self.required_modification}, {self.add_br}"

    def to_json(self):
        return asdict(self)

    toJson = to_json

    def __hash__(self):
        return zlib.crc32(repr(self.name).encode("utf-8"))

    def __eq__(self, other):
        if isinstance(other, Modification):
            return self.name == other.name
        return False
