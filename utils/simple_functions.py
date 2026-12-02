import json
import math
import os
import subprocess
from functools import lru_cache
from typing import Any

_cached_version: str | None = None


@lru_cache(maxsize=8192)
def fetch_json(path: str) -> dict | None:
    """Read and deserialize JSON from a local path.

    Cached per process: the same weapon/preset files are read by many vehicles.
    The returned object is shared, so callers must not mutate it.
    """
    if not path or not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_json(path: str) -> dict | None:
    """Safely deserialize JSON file if it exists."""
    return fetch_json(path)


# Backward-compatibility aliases
myFetch = fetch_json
getJson = get_json


def has_key_case_insensitive(dictionary: dict, key_name: str) -> bool:
    """Check if a dictionary has a key matching key_name case-insensitively."""
    if not isinstance(dictionary, dict) or not key_name:
        return False
    lower_target = key_name.lower()
    return any(k.lower() == lower_target for k in dictionary.keys())


dictHasKeyInsensitive = has_key_case_insensitive


def get_version() -> str | None:
    """Get the game version from the latest Git commit message of the datamine repo.

    The result is cached after the first call.
    """
    global _cached_version
    if _cached_version is not None:
        return _cached_version

    datamine_loc = os.getenv("DATAMINE_LOCATION")
    if not datamine_loc or not os.path.exists(datamine_loc):
        return "Unknown"

    try:
        commit_message = subprocess.check_output(
            ["git", "log", "-1", "--pretty=%B"],
            cwd=datamine_loc,
            text=True
        ).strip()
        _cached_version = commit_message
        return _cached_version
    except (subprocess.CalledProcessError, Exception) as e:
        print(f"Error reading Git commit message: {e}")
        return None


getVersion = get_version


def value_from_dict(dictionary: dict | None, key: str, fallback_value: Any = None) -> Any:
    """Get value from a dictionary with fallback."""
    if not isinstance(dictionary, dict) or key is None:
        return fallback_value
    return dictionary.get(key, fallback_value)


def proper_round(num: float | int) -> int:
    """Round half away from zero."""
    abs_value = abs(num)
    if abs_value - int(abs_value) >= 0.5:
        return int(num) + 1 if num > 0 else int(num) - 1
    return int(num)


def round_by_value(value: float | int, round_value: float) -> float:
    """Round value to the nearest multiple of round_value (port of the game's Squirrel round_by_value)."""
    return math.floor(value / round_value + 0.5) * round_value


def calc_battle_rating_from_rank(economic_rank: int) -> float:
    """Convert an economic rank to a battle rating (port of the game's calcBattleRatingFromRank)."""
    return round(round_by_value(economic_rank / 3.0 + 1, 0.1), 1)


def traverse_shop(shop: Any, lookup_key: str | None = None, lookup_attribute: str = "marketplaceItemdefId") -> bool:
    """Traverse the nested tech tree shop structure looking for a vehicle attribute."""
    if isinstance(shop, list):
        for techtree in shop:
            if traverse_shop(techtree, lookup_key, lookup_attribute):
                return True
    elif isinstance(shop, dict):
        for key, val in shop.items():
            if key not in ("image", "reqAir"):
                if "_group" not in key:
                    if key == lookup_key and isinstance(val, dict) and value_from_dict(val, lookup_attribute) is not None:
                        return True
                else:
                    if traverse_shop(val, lookup_key, lookup_attribute):
                        return True
    return False


def get_type_key(vehicle_type: str) -> str:
    type_key_mapping = {
        'fighter': 'aviation',
        'assault': 'aviation',
        'bomber': 'aviation',
        'attack_helicopter': 'helicopters',
        'utility_helicopter': 'helicopters',
        'tank': 'army',
        'light_tank': 'army',
        'medium_tank': 'army',
        'heavy_tank': 'army',
        'tank_destroyer': 'army',
        'spaa': 'army',
        'lbv': 'army',
        'mbv': 'army',
        'hbv': 'army',
        'exoskeleton': 'army',
        'ship': 'ships',
        'light_cruiser': 'ships',
        'frigate': 'ships',
        'heavy_cruiser': 'ships',
        'battlecruiser': 'ships',
        'destroyer': 'ships',
        'submarine': 'ships',
        'battleship': 'ships'
    }
    return type_key_mapping.get(vehicle_type, 'boats')


def is_vehicle_on_marketplace(shop: dict, identifier: str, country: str, vehicle_type: str) -> bool:
    if not shop:
        return False
    country_key = f"country_{country}"
    type_key = get_type_key(vehicle_type)
    range_data = shop.get(country_key, {}).get(type_key, {}).get("range")
    return traverse_shop(range_data, identifier)


def is_squadron_vehicle(shop: dict, wpcost: dict, identifier: str, country: str, vehicle_type: str) -> bool:
    country_key = f"country_{country}"
    type_key = get_type_key(vehicle_type)
    range_data = shop.get(country_key, {}).get(type_key, {}).get("range") if shop else None
    shop_result = traverse_shop(range_data, identifier, "isClanVehicle")
    wpcost_result = value_from_dict(wpcost.get(identifier, {}) if wpcost else {}, "researchType", False)
    return shop_result or (wpcost_result == "clanVehicle")


def is_pack(shop: dict, identifier: str, country: str, vehicle_type: str) -> bool:
    if not shop:
        return False
    country_key = f"country_{country}"
    type_key = get_type_key(vehicle_type)
    range_data = shop.get(country_key, {}).get(type_key, {}).get("range")
    return traverse_shop(range_data, identifier, "gift")
