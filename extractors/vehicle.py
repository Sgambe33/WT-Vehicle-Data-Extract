from math import floor
from numbers import Number

from classes.BallisticComputer import BallisticComputer
from classes.Engine import Engine
from classes.Modification import Modification
from classes.NightVisionDevice import NightVisionDevice
from classes.Vehicle import Vehicle
from extractors.aerodynamics import create_vehicle_data_aerodynamics
from extractors.presets import create_presets, create_customizable_presets
from extractors.sensors import create_vehicle_sensors
from extractors.weaponry import create_weapons
from utils.constants import (
    URL_VROMFS, WPCOST, UNIT_TAGS, SHOP, MODIFICATIONS,
    SEA_TYPES, GROUND_TYPES, AIR_TYPES, SEA_TYPES2, GROUND_TYPES2, AIR_TYPES2,
    VEHICLE_FETCH_URI,
    ENGINE_HP_AB_MUL_TANK, ENGINE_SPEED_AB_MUL_TANK, ENGINE_SPEED_AB_MUL_SHIP, ENGINE_SPEED_AB_MUL_AIR,
    THERMAL_VISION_GENERATIONS, IR_VISION_GENERATIONS
)
from utils.custom_logging import cLogger
from utils.simple_functions import (
    fetch_json, value_from_dict, get_version, proper_round, calc_battle_rating_from_rank, round_by_value,
    is_vehicle_on_marketplace, is_squadron_vehicle, is_pack
)


def get_vehicle_fetch_url(vehicle_name: str, unit_type_uri: str = '/units/tankmodels') -> str:
    """Get api endpoint of a specific vehicle.

    Args:
        vehicle_name (str): Name of vehicle
        unit_type_uri (str, optional): URI of the vehicle's type. Defaults to '/units/tankmodels'.

    Returns:
        str: api endpoint
    """
    return f'{URL_VROMFS}gamedata{unit_type_uri}/{vehicle_name.lower()}.blkx'


def get_fm_url(fm_file: str) -> str:
    """Get the endpoint of an aircraft's flight model.

    Args:
        fm_file (str): fmFile value found in the aircraft's data, relative to the flightmodels folder
    Returns:
        str: api endpoint
    """
    fm_file = fm_file.lower()
    if not fm_file.endswith('.blk'):
        fm_file += '.blk'
    return f'{URL_VROMFS}gamedata/flightmodels/{fm_file}x'


def create_vehicle(v_name: str, v_fetch_path: str) -> Vehicle | None:
    """Create a Vehicle Object from raw datamine files.

    Args:
        v_name (str): Vehicle's identifier name
        v_fetch_path (str): Vehicle's endpoint path
    Returns:
        Vehicle | None: Vehicle Object or None if parsing fails
    """
    details: dict = fetch_json(get_vehicle_fetch_url(v_name, v_fetch_path))
    if not details:
        return None

    data: Vehicle | None = create_vehicle_data(v_name, details, v_fetch_path, None)
    if data is None:
        return None

    data.has_customizable_weapons = "WeaponSlots" in details
    data.weapons = create_weapons(v_name, details, data.has_customizable_weapons)
    data.presets = create_presets(details, data.has_customizable_weapons, len(data.weapons) > 0)
    data.customizable_presets = create_customizable_presets(details, len(data.weapons) > 0) if data.has_customizable_weapons else None
    return data


def create_vehicle_flight_model(v_name: str, v_details: dict, v_fetch_path: str) -> dict:
    """Fetch an aircraft's flight model.

    Args:
        v_name (str): vehicle's name
        v_details (dict): vehicle's fetched details
        v_fetch_path (str): vehicle's fetch endpoint
    Returns:
        dict: flight model, empty if the vehicle has none or it cannot be fetched
    """
    if "flightmodels" not in v_fetch_path:
        return {}

    fm_file = value_from_dict(v_details, 'fmFile', f'fm/{v_name}.blk')
    try:
        return fetch_json(get_fm_url(fm_file)) or {}
    except FileNotFoundError:
        cLogger.warning(f'Missing flight model {fm_file} for {v_name}')
        return {}


def create_vehicle_data(v_name: str, v_details: dict, v_fetch_path: str, vehicle_type: str | None = None) -> Vehicle | None:
    """Create a vehicle's metadata and statistics.

    Args:
        v_name (str): vehicle's name
        v_details (dict): vehicle's fetched details
        v_fetch_path (str): vehicle's fetch endpoint
        vehicle_type (str | None): unused vehicle type override

    Returns:
        Vehicle | None: Vehicle object
    """
    vehicle_wiki = value_from_dict(v_details, 'wiki', value_from_dict(v_details, 'Wiki'))
    vehicle_data = value_from_dict(WPCOST, v_name)
    vehicle_tags = value_from_dict(value_from_dict(UNIT_TAGS, v_name), "Shop")
    vehicle_phys = value_from_dict(v_details, 'VehiclePhys', value_from_dict(v_details, 'ShipPhys'))
    vehicle_fm = create_vehicle_flight_model(v_name, v_details, v_fetch_path)

    if not vehicle_data or (vehicle_type is not None and value_from_dict(vehicle_data, 'unitMoveType') != vehicle_type):
        cLogger.error(f'{v_name=} is not in WPCOST')
        return None

    vehicle = Vehicle()
    country = value_from_dict(vehicle_data, 'country')
    vehicle.country = country.replace('country_', '').lower() if country is not None else country
    vehicle.identifier = v_name

    tags: dict = value_from_dict(value_from_dict(UNIT_TAGS, v_name), "tags", {})
    types = [x.replace("type_", "").lower() for x in tags.keys() if (x != "boat" or x != "ship") and x.startswith("type_")]
    for v_type in types:
        if v_type in SEA_TYPES2 or v_type in AIR_TYPES2 or v_type in GROUND_TYPES2:
            vehicle.vehicle_type = v_type
            break
    vehicle.vehicle_sub_types = [t for t in types if t != vehicle.vehicle_type]

    vehicle.event = value_from_dict(vehicle_data, 'event', None)
    release_date = value_from_dict(value_from_dict(UNIT_TAGS, v_name), 'releaseDate', None)
    vehicle.release_date = release_date.replace(' 00:00:00', '') if release_date is not None else None
    vehicle.version = get_version()

    vehicle.era = value_from_dict(vehicle_data, 'rank', 0)
    vehicle.arcade_br = calc_battle_rating_from_rank(value_from_dict(vehicle_data, 'economiceraArcade', value_from_dict(vehicle_data, 'economicRankArcade', 0)))
    vehicle.realistic_br = calc_battle_rating_from_rank(value_from_dict(vehicle_data, 'economiceraHistorical', value_from_dict(vehicle_data, 'economicRankHistorical', 0)))
    vehicle.simulator_br = calc_battle_rating_from_rank(value_from_dict(vehicle_data, 'economiceraSimulation', value_from_dict(vehicle_data, 'economicRankSimulation', 0)))

    economic_rank_tank_historical = value_from_dict(vehicle_data, 'economicRankTankHistorical')
    vehicle.realistic_ground_br = calc_battle_rating_from_rank(economic_rank_tank_historical) if economic_rank_tank_historical is not None else vehicle.realistic_br

    economic_rank_simulation = value_from_dict(vehicle_data, 'economiceraSimulation', value_from_dict(vehicle_data, 'economicRankSimulation', 0))
    vehicle.simulator_ground_br = calc_battle_rating_from_rank(economic_rank_simulation) if economic_rank_simulation is not None else vehicle.simulator_br

    vehicle.value = value_from_dict(vehicle_data, 'value', 0)
    vehicle.req_exp = value_from_dict(vehicle_data, 'reqExp', 0)
    vehicle.is_premium = value_from_dict(vehicle_data, 'costGold') is not None

    vehicle.squadron_vehicle = is_squadron_vehicle(SHOP, WPCOST, vehicle.identifier, vehicle.country, vehicle.vehicle_type)
    vehicle.on_marketplace = is_vehicle_on_marketplace(SHOP, vehicle.identifier, vehicle.country, vehicle.vehicle_type)
    vehicle.is_pack = False if (vehicle.on_marketplace or vehicle.squadron_vehicle or not vehicle.is_premium) else is_pack(SHOP, vehicle.identifier, vehicle.country, vehicle.vehicle_type)
    vehicle.ge_cost = value_from_dict(vehicle_data, 'costGold', 0)
    vehicle.crew_total_count = value_from_dict(vehicle_data, 'crewTotalCount', 0)
    vehicle.hull_armor = value_from_dict(vehicle_tags, 'armorThicknessHull', [])
    vehicle.turret_armor = value_from_dict(vehicle_tags, 'armorThicknessTurret', [])

    vehicle_phys_mass = value_from_dict(vehicle_phys, 'Mass', value_from_dict(vehicle_phys, 'mass'))
    if vehicle_phys_mass is not None:
        empty_mass = value_from_dict(vehicle_phys_mass, 'Empty', 0)
        fuel_mass = value_from_dict(vehicle_phys_mass, 'Fuel', 0)
        vehicle.mass = int(empty_mass + fuel_mass)
    elif "flightmodels" in v_fetch_path or vehicle.vehicle_type in AIR_TYPES:
        try:
            fm_path: str = value_from_dict(v_details, "fmFile")
            fm_key = fm_path.replace("fm/", "").replace(".blk", "") if fm_path else v_name
            flight_model: dict = fetch_json(get_vehicle_fetch_url(fm_key, VEHICLE_FETCH_URI['air_fm'])) or {}

            mass_object: dict = value_from_dict(flight_model, 'Mass', {})
            empty_mass = value_from_dict(mass_object, 'EmptyMass', 0)
            fuel_mass = value_from_dict(mass_object, 'MaxFuelMass0', 0)
            oil_mass = value_from_dict(mass_object, 'OilMass', 0)
            vehicle.mass = int(empty_mass + fuel_mass + oil_mass)
        except Exception as e:
            cLogger.warning(f'Could not load flight model mass for {v_name}: {e}')
            vehicle.mass = 0
    else:
        vehicle.mass = 0

    vehicle.train1_cost = value_from_dict(vehicle_data, 'trainCost', 0)
    vehicle.train2_cost = value_from_dict(vehicle_data, 'train2Cost', 0)
    vehicle.train3_cost_gold = value_from_dict(vehicle_data, 'train3Cost_gold', 0)
    vehicle.train3_cost_exp = value_from_dict(vehicle_data, 'train3Cost_exp', 0)
    vehicle.sl_mul_arcade = value_from_dict(vehicle_data, 'rewardMulArcade', 0.0)
    vehicle.sl_mul_realistic = value_from_dict(vehicle_data, 'rewardMulHistorical', 0.0)
    vehicle.sl_mul_simulator = value_from_dict(vehicle_data, 'rewardMulSimulation', 0.0)
    vehicle.exp_mul = value_from_dict(vehicle_data, 'expMul', 0.0)
    vehicle.repair_time_arcade = value_from_dict(vehicle_data, 'repairTimeHrsArcade', 0)
    vehicle.repair_time_realistic = value_from_dict(vehicle_data, 'repairTimeHrsHistorical', 0)
    vehicle.repair_time_simulator = value_from_dict(vehicle_data, 'repairTimeHrsSimulation', 0)
    vehicle.repair_time_no_crew_arcade = value_from_dict(vehicle_data, 'repairTimeHrsNoCrewArcade', 0)
    vehicle.repair_time_no_crew_realistic = value_from_dict(vehicle_data, 'repairTimeHrsNoCrewHistorical', 0)
    vehicle.repair_time_no_crew_simulator = value_from_dict(vehicle_data, 'repairTimeHrsNoCrewSimulation', 0)
    vehicle.repair_cost_arcade = value_from_dict(vehicle_data, 'repairCostArcade', 0)
    vehicle.repair_cost_realistic = value_from_dict(vehicle_data, 'repairCostHistorical', 0)
    vehicle.repair_cost_simulator = value_from_dict(vehicle_data, 'repairCostSimulation', 0)
    vehicle.repair_cost_per_min_arcade = value_from_dict(vehicle_data, 'repairCostPerMinArcade', 0)
    vehicle.repair_cost_per_min_realistic = value_from_dict(vehicle_data, 'repairCostPerMinHistorical', 0)
    vehicle.repair_cost_per_min_simulator = value_from_dict(vehicle_data, 'repairCostPerMinSimulation', 0)
    vehicle.repair_cost_full_upgraded_arcade = value_from_dict(vehicle_data, 'repairCostFullUpgradedArcade', 0)
    vehicle.repair_cost_full_upgraded_realistic = value_from_dict(vehicle_data, 'repairCostFullUpgradedHistorical', 0)
    vehicle.repair_cost_full_upgraded_simulator = value_from_dict(vehicle_data, 'repairCostFullUpgradedSimulation', 0)
    vehicle.required_vehicle = value_from_dict(vehicle_data, 'reqAir', None)

    # Sub-nation and research bonus metadata
    operator_raw = value_from_dict(value_from_dict(UNIT_TAGS, v_name), 'operatorCountry')
    if isinstance(operator_raw, list):
        valid_ops = [x.replace('country_', '').lower() for x in operator_raw if isinstance(x, str) and x != 'country_invisible']
        vehicle.operator_country = valid_ops[0] if valid_ops else None
    elif isinstance(operator_raw, str) and operator_raw != 'country_invisible':
        vehicle.operator_country = operator_raw.replace('country_', '').lower()
    else:
        vehicle.operator_country = None
    vehicle.has_nation_bonus = bool(value_from_dict(vehicle_data, 'doesItGiveNationBonus', False))

    # Naval specifications
    vehicle.displacement = value_from_dict(vehicle_tags, 'displacement')
    vehicle.citadel_armor = value_from_dict(vehicle_tags, 'armorThicknessCitadel', [])
    vehicle.main_turret_armor = value_from_dict(vehicle_tags, 'armorThicknessTurretMainCaliber', [])
    vehicle.minimum_crew_alive_count = value_from_dict(vehicle_data, 'minCrewMemberAliveCount', 0)
    fire_directing = value_from_dict(value_from_dict(v_details, 'sensors', {}), 'fireDirecting')
    if fire_directing:
        if isinstance(fire_directing, list) and len(fire_directing) > 0:
            fd = fire_directing[0]
            vehicle.fire_director = {
                'measure_accuracy': fd.get('measureAccuracy'),
                'target_lock_time': fd.get('targetLockTime'),
                'calc_time': fd.get('calcTime'),
                'rotation_speed': fd.get('rotationSpeed')
            }
        elif isinstance(fire_directing, dict):
            vehicle.fire_director = {
                'measure_accuracy': fire_directing.get('measureAccuracy'),
                'target_lock_time': fire_directing.get('targetLockTime'),
                'calc_time': fire_directing.get('calcTime'),
                'rotation_speed': fire_directing.get('rotationSpeed')
            }

    # Ground Combat & Tank Dynamics
    common_weapons = value_from_dict(v_details, 'commonWeapons', {})
    weapon_items = value_from_dict(common_weapons, 'Weapon', [])
    if isinstance(weapon_items, dict):
        weapon_items = [weapon_items]
    if isinstance(weapon_items, list) and len(weapon_items) > 0:
        main_weapon = weapon_items[0]
        limits = value_from_dict(main_weapon, 'limits', {})
        pitch_limits = value_from_dict(limits, 'pitch')
        if isinstance(pitch_limits, (list, tuple)) and len(pitch_limits) >= 2:
            vehicle.gun_depression = float(pitch_limits[0])
            vehicle.gun_elevation = float(pitch_limits[1])
        vehicle.turret_traverse_speed = value_from_dict(main_weapon, 'speedYaw', value_from_dict(vehicle_data, 'turretSpeed'))
        vehicle.gun_elevation_speed = value_from_dict(main_weapon, 'speedPitch')
        vehicle.main_gun_ammo_capacity = value_from_dict(main_weapon, 'bullets', 0)

        gun_stab = value_from_dict(main_weapon, 'gunStabilizer')
        if isinstance(gun_stab, dict):
            has_v = bool(gun_stab.get('hasVertical', False))
            has_h = bool(gun_stab.get('hasHorizontal', False))
            max_spd = float(gun_stab.get('horizontalSpeedLimitKPH', gun_stab.get('verticalSpeedLimitKPH', 0.0)))
            vehicle.gun_stabilizer = {
                'has_vertical': has_v,
                'has_horizontal': has_h,
                'max_speed_kph': max_spd
            }

    # Rangefinder and ESS from modifications
    mods_dict = value_from_dict(vehicle_data, 'modifications', {})
    if any(m in mods_dict for m in ('modern_tank_laser_rangefinder', 'tank_laser_rangefinder', 'laser_rangefinder')):
        vehicle.rangefinder_type = "laser"
    elif any(m in mods_dict for m in ('tank_rangefinder', 'tank_rangefinder_optical')):
        vehicle.rangefinder_type = "optical"
    else:
        vehicle.rangefinder_type = None
    vehicle.has_ess = 'tank_engine_smoke_screen_system' in mods_dict

    # Sensors (Radars, RWR, IRST, MAW, LWS)
    radars, rwr, irst, has_maw, has_lws = create_vehicle_sensors(v_details)
    vehicle.radars = radars
    vehicle.rwr = rwr
    vehicle.irst = irst
    vehicle.has_maw = has_maw
    vehicle.has_lws = has_lws

    vehicle.engine = create_vehicle_data_engine(v_fetch_path, vehicle_phys, vehicle_tags)
    vehicle.aerodynamics = create_vehicle_data_aerodynamics(vehicle_wiki, vehicle_tags, vehicle_fm) if vehicle.vehicle_type in AIR_TYPES else None
    vehicle.modifications = sorted(create_vehicle_data_modifications(vehicle_data), key=lambda m: (m.tier, m.name or ""))
    ir_dev, th_dev = create_vehicle_night_vision(v_details, vehicle.vehicle_type)
    vehicle.ir_devices = ir_dev
    vehicle.thermal_devices = th_dev
    vehicle.ballistic_computer = create_vehicle_ballistic_computer(v_details, vehicle.vehicle_type)
    return vehicle


def create_vehicle_data_engine(v_fetch_path: str, vehicle_phys: dict, vehicle_tags: dict) -> Engine:
    """Create vehicle engine data from physics and tag dictionaries."""
    final_engine = Engine()

    if "ships" in v_fetch_path:
        engine = value_from_dict(vehicle_phys, 'engines')
        max_speed = value_from_dict(engine, 'maxSpeed', 0)
        max_rev_speed = value_from_dict(engine, 'maxRevSpeed', value_from_dict(engine, 'maxReverseSpeed', 0))
        final_engine.max_speed_rb_sb = floor(max_speed * 3.6 if isinstance(max_speed, float) else max_speed[0] * 3.6)
        final_engine.max_reverse_speed_rb_sb = floor(max_rev_speed * 3.6 if isinstance(max_rev_speed, Number) else max_rev_speed[0] * 3.6)
        final_engine.max_speed_ab = proper_round(final_engine.max_speed_rb_sb * ENGINE_SPEED_AB_MUL_SHIP)
        final_engine.max_reverse_speed_ab = proper_round(final_engine.max_reverse_speed_rb_sb * ENGINE_SPEED_AB_MUL_SHIP)

    elif "flightmodels" in v_fetch_path:
        final_engine.max_speed_rb_sb = floor(value_from_dict(vehicle_tags, "maxSpeed", 0) * 3.6)
        final_engine.max_speed_ab = proper_round(final_engine.max_speed_rb_sb * ENGINE_SPEED_AB_MUL_AIR)

    elif "tankmodels" in v_fetch_path:
        engine = value_from_dict(vehicle_phys, 'engine')
        mechanics = value_from_dict(vehicle_phys, 'mechanics', value_from_dict(vehicle_phys, 'Mechanics'))
        drive_gear_radius = value_from_dict(mechanics, "driveGearRadius", 0)
        main_gear_ratio = value_from_dict(mechanics, "mainGearRatio", 0)
        side_gear_ratio = value_from_dict(mechanics, "sideGearRatio", 0)
        gears = value_from_dict(value_from_dict(mechanics, "gearRatios"), 'ratio')
        final_engine.max_rpm = value_from_dict(engine, 'maxRPM', 0)
        final_engine.min_rpm = value_from_dict(engine, 'minRPM', 0)
        final_engine.horse_power_rb_sb = int(value_from_dict(engine, 'horsePowers', 0))
        final_engine.horse_power_ab = proper_round(final_engine.horse_power_rb_sb * ENGINE_HP_AB_MUL_TANK)

        try:
            final_engine.max_speed_rb_sb = floor(((final_engine.max_rpm * drive_gear_radius) / (main_gear_ratio * side_gear_ratio * gears[-1])) * 0.12 * 3.14)
            final_engine.max_reverse_speed_rb_sb = floor(((final_engine.max_rpm * drive_gear_radius) / (main_gear_ratio * side_gear_ratio * gears[0])) * 0.12 * 3.14)
        except Exception:
            cLogger.error(f'Error while creating engine for {v_fetch_path}')
            final_engine.max_speed_rb_sb = 0
            final_engine.max_reverse_speed_rb_sb = 0

        final_engine.max_speed_ab = int(proper_round(final_engine.max_speed_rb_sb * ENGINE_SPEED_AB_MUL_TANK))
        final_engine.max_reverse_speed_ab = int(proper_round(final_engine.max_reverse_speed_rb_sb * ENGINE_SPEED_AB_MUL_TANK))

    return final_engine


def create_vehicle_data_modifications(vehicle_wpcost: dict) -> set[Modification]:
    modifications: dict = vehicle_wpcost.get('modifications', {})
    final_modifications = set()
    for mod_name, mod in modifications.items():
        if value_from_dict(mod, 'tier', 0) == 0:
            continue
        modification = Modification()
        modification.name = mod_name
        modification.tier = value_from_dict(mod, 'tier', 0)
        modification.req_exp = value_from_dict(mod, 'reqExp', 0)
        modification.ge_cost = value_from_dict(mod, 'costGold', 0) if value_from_dict(mod, 'openCostGold') is None else value_from_dict(mod, 'openCostGold', 0)
        modification.required_modification = value_from_dict(mod, 'reqModification')
        modification.value = value_from_dict(mod, 'value', 0)
        modification.repair_coeff = value_from_dict(mod, 'repairCostCoef', 0.0)
        add_mrank = value_from_dict(mod, 'addMrank')
        modification.add_br = round(round_by_value(add_mrank / 3.0, 0.1), 1) if add_mrank else 0
        mod_dict = value_from_dict(MODIFICATIONS, modification.name)
        if mod_dict is not None:
            icon = value_from_dict(mod_dict, 'image')
            modification.mod_class = value_from_dict(mod_dict, 'modClass')
            if icon is not None:
                icon = icon.replace("#ui/gameuiskin#", "modifications/").replace("!", "").replace(".avif", "")
                modification.icon = icon + ".png"
        final_modifications.add(modification)
    return final_modifications


def create_vehicle_night_vision(v_details: dict, vehicle_type: str) -> tuple[NightVisionDevice | None, NightVisionDevice | None]:
    """Create vehicle's night vision and thermal imaging devices."""
    modifications: dict = value_from_dict(v_details, 'modifications')

    night_vision_modification = None
    if vehicle_type in SEA_TYPES2:
        return None, None
    elif vehicle_type in AIR_TYPES2:
        if modifications is None or 'heli_night_vision_system' not in modifications:
            return None, None
        night_vision_modification = value_from_dict(modifications, 'heli_night_vision_system')
    elif vehicle_type in GROUND_TYPES2:
        if modifications is None or 'night_vision_system' not in modifications:
            return None, None
        night_vision_modification = value_from_dict(modifications, 'night_vision_system')

    if night_vision_modification is not None:
        effects = value_from_dict(night_vision_modification, 'effects')
        night_vision_devices = value_from_dict(effects, 'nightVision')
    else:
        night_vision_devices = value_from_dict(v_details, 'night_vision')

    if not night_vision_devices:
        return None, None

    ir_devices = NightVisionDevice()
    thermal_devices = NightVisionDevice()

    device_mapping = {
        "gunnerThermal": (thermal_devices, "gunner_device", THERMAL_VISION_GENERATIONS),
        "pilotThermal": (thermal_devices, "pilot_device", THERMAL_VISION_GENERATIONS),
        "sightTPodThermal": (thermal_devices, "targeting_pod_device", THERMAL_VISION_GENERATIONS),
        "sightThermal": (thermal_devices, "sight_device", THERMAL_VISION_GENERATIONS),
        "driverThermal": (thermal_devices, "driver_device", THERMAL_VISION_GENERATIONS),
        "commanderViewThermal": (thermal_devices, "commander_device", THERMAL_VISION_GENERATIONS),
        "gunnerIr": (ir_devices, "gunner_device", IR_VISION_GENERATIONS),
        "pilotIr": (ir_devices, "pilot_device", IR_VISION_GENERATIONS),
        "sightTPodIr": (ir_devices, "targeting_pod_device", IR_VISION_GENERATIONS),
        "sightIr": (ir_devices, "sight_device", IR_VISION_GENERATIONS),
        "driverIr": (ir_devices, "driver_device", IR_VISION_GENERATIONS),
        "commanderViewIr": (ir_devices, "commander_device", IR_VISION_GENERATIONS),
    }

    for device in night_vision_devices:
        if device in device_mapping:
            device_obj, attribute, generation_dict = device_mapping[device]
            resolution = tuple(value_from_dict(night_vision_devices.get(device), 'resolution', ()))
            setattr(device_obj, attribute, generation_dict.get(resolution))

    ir_res = None if ir_devices.is_all_null() else ir_devices
    th_res = None if thermal_devices.is_all_null() else thermal_devices
    return ir_res, th_res


def create_vehicle_ballistic_computer(v_details: dict, vehicle_type: str) -> BallisticComputer | None:
    """Create vehicle's ballistic computer for aircraft."""
    if vehicle_type in SEA_TYPES or vehicle_type in GROUND_TYPES:
        return None

    ballistic_computer = BallisticComputer()
    ballistic_computer.has_gun_ccip = bool(value_from_dict(v_details, 'haveCCIPForGun', False))
    ballistic_computer.has_turret_ccip = bool(value_from_dict(v_details, 'haveCCIPForTurret', False))
    ballistic_computer.has_bombs_ccip = bool(value_from_dict(v_details, 'haveCCIPForBombs', False))
    ballistic_computer.has_rocket_ccip = bool(value_from_dict(v_details, 'haveCCIPForRocket', False))
    ballistic_computer.has_gun_ccrp = bool(value_from_dict(v_details, 'haveCCRPForGun', False))
    ballistic_computer.has_turret_ccrp = bool(value_from_dict(v_details, 'haveCCRPForTurret', False))
    ballistic_computer.has_bombs_ccrp = bool(value_from_dict(v_details, 'haveCCRPForBombs', False))
    ballistic_computer.has_rocket_ccrp = bool(value_from_dict(v_details, 'haveCCRPForRocket', False))

    if ballistic_computer.is_all_false():
        return None

    return ballistic_computer
