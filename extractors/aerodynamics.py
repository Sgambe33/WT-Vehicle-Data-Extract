from classes.Aerodynamics import Aerodynamics
from utils.simple_functions import value_from_dict


def get_fm_wing_plane(vehicle_fm: dict) -> dict:
    """Get an aircraft's wing plane.

    Fixed wings sit under Aerodynamics.WingPlane, swing wings are instead described by one
    Aerodynamics.WingPlaneSweepN per sweep step. The fully spread step is the one reported, as
    that is the span and area an aircraft is usually quoted with.

    Args:
        vehicle_fm (dict): aircraft's fetched flight model
    Returns:
        dict: wing plane, empty if the flight model has no wing (helicopters)
    """
    aerodynamics = value_from_dict(vehicle_fm, 'Aerodynamics')
    if not isinstance(aerodynamics, dict):
        return {}

    wing_plane = value_from_dict(aerodynamics, 'WingPlane')
    if isinstance(wing_plane, dict):
        return wing_plane

    sweeps = [
        plane for name, plane in aerodynamics.items()
        if name.startswith('WingPlaneSweep') and isinstance(plane, dict)
    ]
    return min(sweeps, key=lambda plane: value_from_dict(plane, 'Sweep', 0)) if sweeps else {}


def get_fm_wing_area(vehicle_fm: dict) -> float:
    """Sum an aircraft's wing panel areas.

    The flight models come in two layouts: the newer one nests the panels under the wing plane
    (LeftIn, LeftMid, ...) while the older one keeps them at the root under Areas (WingLeftIn,
    WingLeftMid, ...). Only the In/Mid/Out panels count towards the wing area, control surfaces
    and wing cuts do not.

    Args:
        vehicle_fm (dict): aircraft's fetched flight model
    Returns:
        float: wing area in m^2, 0 if the flight model carries no panel data
    """
    areas = value_from_dict(get_fm_wing_plane(vehicle_fm), 'Areas')
    prefix = ''
    if not isinstance(areas, dict):
        areas = value_from_dict(vehicle_fm, 'Areas')
        prefix = 'Wing'
    if not isinstance(areas, dict):
        return 0.0

    return round(sum(
        area for panel, area in areas.items()
        if panel.startswith(prefix) and panel.endswith(('In', 'Mid', 'Out')) and isinstance(area, (int, float))
    ), 3)


def create_vehicle_data_aerodynamics(vehicle_wiki: dict, vehicle_tags: dict, vehicle_fm: dict) -> Aerodynamics:
    """Create vehicle's aerodynamics data (aircrafts only).

    Args:
        vehicle_wiki: Wiki metadata dict
        vehicle_tags: Vehicle tags dict
        vehicle_fm: Flight model dict
    Returns:
        Aerodynamics: Aerodynamics data object
    """
    wiki = value_from_dict(vehicle_wiki, 'general', value_from_dict(vehicle_wiki, 'General'))
    mass = value_from_dict(vehicle_fm, 'Mass')
    wing_plane = get_fm_wing_plane(vehicle_fm)

    aerodynamics = Aerodynamics()
    aerodynamics.length = value_from_dict(wiki, 'length', value_from_dict(vehicle_fm, 'Length', 0))
    aerodynamics.wingspan = value_from_dict(wiki, 'wingspan', value_from_dict(wing_plane, 'Span', value_from_dict(vehicle_fm, 'Wingspan', 0)))
    aerodynamics.wing_area = value_from_dict(wiki, 'wingArea', get_fm_wing_area(vehicle_fm))
    aerodynamics.empty_weight = value_from_dict(wiki, 'emptyWeight', value_from_dict(mass, 'EmptyMass', 0))
    aerodynamics.max_takeoff_weight = value_from_dict(wiki, 'maxTakeoffWeight', value_from_dict(mass, 'Takeoff', 0))
    aerodynamics.max_altitude = value_from_dict(vehicle_tags, 'maxAltitude', 0)
    aerodynamics.turn_time = value_from_dict(vehicle_tags, 'turnTime', 0)
    aerodynamics.runway_length_required = value_from_dict(vehicle_tags, 'airfieldLen', 0)
    aerodynamics.max_speed_at_altitude = value_from_dict(vehicle_fm, 'MaxSpeedAtAltitude', 0)

    return aerodynamics
