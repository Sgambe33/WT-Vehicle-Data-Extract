from utils.constants import COUNTRIES, VEHICLE_FETCH_URI
from utils.custom_logging import cLogger
from utils.simple_functions import (
    fetch_json,
    get_json,
    myFetch,
    getJson,
    value_from_dict,
    proper_round,
    get_version,
    getVersion,
    has_key_case_insensitive,
    dictHasKeyInsensitive,
)

__all__ = [
    "COUNTRIES",
    "VEHICLE_FETCH_URI",
    "cLogger",
    "fetch_json",
    "get_json",
    "myFetch",
    "getJson",
    "value_from_dict",
    "proper_round",
    "get_version",
    "getVersion",
    "has_key_case_insensitive",
    "dictHasKeyInsensitive",
    "create_vehicle",
]


def __getattr__(name: str):
    """Lazy re-export from extractors to prevent circular imports."""
    import extractors
    if hasattr(extractors, name):
        return getattr(extractors, name)
    raise AttributeError(f"module 'utils' has no attribute '{name}'")
