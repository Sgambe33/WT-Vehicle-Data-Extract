import copy
import re
from classes.Ammo import Ammo
from classes.Preset import Preset
from classes.Weapon import Weapon
from utils.constants import (
    URL_VROMFS, CANNON_TYPE, ROCKET_TYPE, TORPEDO_TYPE, BOMB_TYPE,
    BOOSTER_TYPE, CONTAINER_TYPE, EXTFUELTANK_TYPE, CANNON_NAME,
    ROCKET_NAME, TORPEDO_NAME, BOMB_NAME, BOOSTER_NAME, CONTAINER_NAME,
    EXTFUELTANK_NAME
)
from utils.custom_logging import cLogger
from utils.simple_functions import fetch_json, has_key_case_insensitive, value_from_dict
from utils.update_localization import ALL_WEAPONS, ALL_AMMOS, ALL_EXPLOSIVES, ALL_AMMO_TYPES


def get_guns_url(gun_path: str) -> str:
    """Get api endpoint of a specific gun.

    Args:
        gun_path (str): gun's path found in Vehicle Data
    Returns:
        str: api endpoint
    """
    return f'{URL_VROMFS}{gun_path.lower()}x'


def group_and_increment(set_of_items, property_name: str) -> list:
    """Group items by a property and sum up their counts."""
    item_dict = {}
    for item in set_of_items:
        property_value = getattr(item, property_name)
        if property_value not in item_dict:
            item_dict[property_value] = item
        else:
            item_dict[property_value].count += item.count
    return list(item_dict.values())


def create_ammo(raw_ammo: dict) -> Ammo:
    explosive_type = value_from_dict(raw_ammo, 'explosiveType')
    explosive_mass = value_from_dict(raw_ammo, 'explosiveMass')

    name = value_from_dict(raw_ammo, 'bombName', value_from_dict(raw_ammo, 'bulletName'))
    _type = value_from_dict(raw_ammo, 'bombType', value_from_dict(raw_ammo, 'bulletType'))
    mass = value_from_dict(raw_ammo, 'mass')
    mass = mass[0] if isinstance(mass, list) else mass

    speed = value_from_dict(raw_ammo, 'maxSpeedInWater',
                            value_from_dict(raw_ammo, 'speed', value_from_dict(raw_ammo, 'maxSpeed')))
    caliber = value_from_dict(raw_ammo, 'caliber')
    max_distance = value_from_dict(raw_ammo, 'distToLive', value_from_dict(raw_ammo, 'maxDistance'))

    out = Ammo()
    out.name = name
    out.type = _type[0] if isinstance(_type, list) else _type
    out.caliber = caliber
    out.mass = mass
    out.speed = speed
    out.max_distance = max_distance
    out.explosive_type = explosive_type
    out.explosive_mass = explosive_mass

    # For localization tracking
    if out.name is not None:
        if isinstance(out.name, list):
            out.name = out.name[0]
        ALL_AMMOS.add(out.name)
    if out.explosive_type is not None:
        ALL_EXPLOSIVES.add(explosive_type)
    if out.type is not None:
        ALL_AMMO_TYPES.add(out.type)
    return out


def get_ammos_by_weapon(weapon_type: str, all_weapons: dict, all_weapons_keys=None) -> set[Ammo]:
    if all_weapons_keys is None:
        all_weapons_keys = list(all_weapons.keys())

    final_ammos: set[Ammo] = set()
    for key in all_weapons_keys:
        raw_ammo = None
        key_value = value_from_dict(all_weapons, key)

        if (isinstance(key_value, dict) or isinstance(key_value, list)) and key.lower() == weapon_type.lower():
            raw_ammo = key_value
        elif isinstance(key_value, dict) and has_key_case_insensitive(key_value, weapon_type):
            raw_ammo = value_from_dict(key_value, weapon_type)

        if not raw_ammo:
            continue

        raw_ammo = raw_ammo if isinstance(raw_ammo, list) else [raw_ammo]
        for _ammo in raw_ammo:
            ammo = create_ammo(_ammo)
            final_ammos.add(ammo)

    return final_ammos


def create_weapon_details(weapon_path: str, count: int = 1) -> Weapon | None:
    """Create Weapon Object from path.

    Args:
        weapon_path (str): Weapon's BLK path
        count (int): Weapon count
    Returns:
        Weapon: Created weapon object or None
    """
    if not weapon_path.endswith(".blk"):
        weapon_path += ".blk"

    weapon_blkx: dict = fetch_json(get_guns_url(weapon_path))
    if not weapon_blkx:
        return None

    name_regex = re.findall(r'.*\/(.*).blk', weapon_path)
    weapon_name = name_regex[0] if name_regex else weapon_path

    weapon_type = value_from_dict(weapon_blkx, 'weaponType')

    is_rocket: bool = bool(value_from_dict(weapon_blkx, ROCKET_NAME) or has_key_case_insensitive(weapon_blkx, ROCKET_TYPE) or value_from_dict(weapon_blkx, ROCKET_TYPE))
    is_cannon: bool = bool(value_from_dict(weapon_blkx, CANNON_NAME) or has_key_case_insensitive(weapon_blkx, CANNON_TYPE) or value_from_dict(weapon_blkx, CANNON_TYPE) or weapon_type in (-1, 1, 3))
    is_torpedo: bool = bool(value_from_dict(weapon_blkx, TORPEDO_NAME) or has_key_case_insensitive(weapon_blkx, TORPEDO_TYPE) or value_from_dict(weapon_blkx, TORPEDO_TYPE) or weapon_type == 1)
    is_bomb: bool = bool(value_from_dict(weapon_blkx, BOMB_NAME) or has_key_case_insensitive(weapon_blkx, BOMB_TYPE) or value_from_dict(weapon_blkx, BOMB_TYPE))
    is_booster: bool = bool(value_from_dict(weapon_blkx, BOOSTER_NAME) or has_key_case_insensitive(weapon_blkx, BOOSTER_TYPE) or value_from_dict(weapon_blkx, BOOSTER_TYPE))
    is_container: bool = bool(value_from_dict(weapon_blkx, CONTAINER_NAME) or has_key_case_insensitive(weapon_blkx, CONTAINER_TYPE) or value_from_dict(weapon_blkx, CONTAINER_TYPE))
    is_extfueltank: bool = bool(value_from_dict(weapon_blkx, EXTFUELTANK_NAME) or has_key_case_insensitive(weapon_blkx, EXTFUELTANK_TYPE) or value_from_dict(weapon_blkx, EXTFUELTANK_TYPE))

    valid = weapon_type is not None or is_rocket or is_torpedo or is_cannon or is_bomb or is_booster or is_container or is_extfueltank
    if not valid:
        cLogger.error(f"The weapon {weapon_name} type is missing {get_guns_url(weapon_path)}")
        return None

    final_ammos: set[Ammo] = set()
    all_weapons_keys = list(weapon_blkx.keys())

    if is_cannon:
        final_ammos = get_ammos_by_weapon('bullet', weapon_blkx, all_weapons_keys)
    elif is_rocket:
        final_ammos = get_ammos_by_weapon('rocket', weapon_blkx, all_weapons_keys)
    elif is_torpedo:
        final_ammos = get_ammos_by_weapon('torpedo', weapon_blkx, all_weapons_keys)
    elif is_bomb:
        final_ammos = get_ammos_by_weapon('bomb', weapon_blkx, all_weapons_keys)
    elif is_booster:
        final_ammos = get_ammos_by_weapon('payload', weapon_blkx, all_weapons_keys)
    elif is_container:
        return create_weapon_details(weapon_blkx['blk'], weapon_blkx['bullets'])
    elif is_extfueltank:
        final_ammos = get_ammos_by_weapon('payload', weapon_blkx, all_weapons_keys)

    weapon = Weapon()
    weapon.name = weapon_name
    weapon.weapon_type = CANNON_NAME if is_cannon else ROCKET_NAME if is_rocket else TORPEDO_NAME if is_torpedo else BOMB_NAME if is_bomb else BOOSTER_NAME if is_booster else CONTAINER_NAME
    weapon.count = count
    weapon.ammos = final_ammos

    ALL_WEAPONS.add(weapon.name)
    return weapon


def create_weapons(v_name: str, v_details: dict, customizable: bool = False):
    """Create Gun and Preset objects for a vehicle.

    Args:
        v_name: Vehicle name
        v_details: Vehicle details dictionary
        customizable: Whether the vehicle has weapon slots
    Returns:
        set: Presets or Weapons
    """
    final_weapons: set[Weapon] = set()
    final_presets: set[Preset] = set()

    if customizable:
        if value_from_dict(v_details, 'commonWeapons') == {}:
            return final_weapons
        default_weapons = value_from_dict(value_from_dict(v_details, 'WeaponSlots'), 'WeaponSlot', [])
        if len(default_weapons) == 0:
            return final_weapons

        weapon_presets = value_from_dict(default_weapons, 'WeaponPreset', [])
        if isinstance(weapon_presets, list):
            for gun in weapon_presets:
                preset = Preset()
                preset.name = gun['name']

                if isinstance(value_from_dict(gun, 'Weapon'), list):
                    for gun_part in value_from_dict(gun, 'Weapon'):
                        if "dummy" not in gun_part.get('blk', ''):
                            wp = create_weapon_details(gun_part['blk'])
                            if wp:
                                preset.weapons.append(wp)

                final_presets.add(copy.deepcopy(preset))
                preset.weapons.clear()

        elif isinstance(weapon_presets, dict):
            preset = Preset()
            preset.name = weapon_presets.get('name')
            weapons_list = weapon_presets.get('Weapon', [])
            if isinstance(weapons_list, list):
                for gun in weapons_list:
                    if "dummy" not in gun.get('blk', ''):
                        wp = create_weapon_details(gun['blk'])
                        if wp:
                            preset.weapons.append(wp)

            preset.weapons = group_and_increment(preset.weapons, 'name')
            final_presets.add(copy.deepcopy(preset))
            preset.weapons.clear()

        return final_presets
    else:
        vehicle_file_weapons = value_from_dict(value_from_dict(v_details, 'commonWeapons'), 'Weapon', [])
        vehicle_file_weapons = [vehicle_file_weapons] if isinstance(vehicle_file_weapons, dict) else vehicle_file_weapons

        for weapon in vehicle_file_weapons:
            weapon_path: str = value_from_dict(weapon, 'blk')
            if weapon_path is None:
                cLogger.warning(f'{v_name} weapon weapon_path does not exist')
                continue
            weapon_path = weapon_path if weapon_path.endswith('.blk') else f'{weapon_path}.blk'
            if weapon_path.endswith('dummy_weapon.blk'):
                continue

            weapon_details = create_weapon_details(weapon_path)
            if weapon_details:
                final_weapons.add(weapon_details)

        return group_and_increment(final_weapons, 'name')
