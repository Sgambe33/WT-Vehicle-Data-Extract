from dataclasses import dataclass, asdict


@dataclass
class NightVisionDevice:
    # For tanks
    commander_device: str | None = None
    driver_device: str | None = None

    # For air units
    pilot_device: str | None = None
    sight_device: str | None = None
    targeting_pod_device: str | None = None

    # Common
    gunner_device: str | None = None

    def __str__(self) -> str:
        return (f"NightVisionDevice(commander_device={self.commander_device}, "
                f"driver_device={self.driver_device}, pilot_device={self.pilot_device}, "
                f"sight_device={self.sight_device}, targeting_pod_device={self.targeting_pod_device}, "
                f"gunner_device={self.gunner_device})")

    def is_all_null(self) -> bool:
        return all(value is None for value in asdict(self).values())

    def to_json(self):
        return asdict(self)

    toJson = to_json