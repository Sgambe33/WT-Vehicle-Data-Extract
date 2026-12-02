import copy
import re
from classes.CustomizablePreset import CustomizablePreset
from classes.Preset import Preset
from classes.Pylon import Pylon
from extractors.weaponry import create_weapon_details, get_guns_url, group_and_increment
from utils.custom_logging import cLogger
from utils.simple_functions import fetch_json, value_from_dict


def create_presets(v_details: dict, customizable: bool, has_offensive_weapons: bool) -> list[Preset]:
    """Create weapon presets for a vehicle.

    Args:
        v_details: Vehicle details dictionary
        customizable: Whether the vehicle supports customizable loadouts
        has_offensive_weapons: Whether the vehicle has default offensive weapons
    Returns:
        list[Preset]: List of preset loadouts
    """
    final_presets: list[Preset] = []
    weapon_presets = value_from_dict(v_details, 'weapon_presets')
    presets = value_from_dict(weapon_presets, 'preset')

    # Filter out default presets (no preset in-game)
    if isinstance(presets, dict):
        return []
    if not isinstance(presets, list):
        return []

    if customizable:
        weapon_slots = value_from_dict(v_details, 'WeaponSlots')
        weapon_slot: list = value_from_dict(weapon_slots, 'WeaponSlot', [])
        slot_hashmap = {slot['index']: weapon_slot.index(slot) for slot in weapon_slot if 'index' in slot}

        for preset in presets[1:] if has_offensive_weapons else presets:
            final_preset = Preset()
            final_preset.name = preset['name']
            preset_details = value_from_dict(fetch_json(get_guns_url(preset['blk'])), 'Weapon', [])
            if isinstance(preset_details, dict):
                preset_details = [preset_details]

            for weapon_of_preset in preset_details:
                slot_idx = slot_hashmap.get(weapon_of_preset.get('slot'))
                if slot_idx is None or slot_idx >= len(weapon_slot):
                    continue
                pylon_guns = value_from_dict(weapon_slot[slot_idx], 'WeaponPreset')

                if isinstance(pylon_guns, dict):
                    weapons_in_pylon = pylon_guns.get('Weapon')
                    if isinstance(weapons_in_pylon, list):
                        for weapon in weapons_in_pylon:
                            if "dummy" not in value_from_dict(weapon, 'blk', ''):
                                wp = create_weapon_details(weapon['blk'])
                                if wp:
                                    final_preset.weapons.append(wp)
                    elif isinstance(weapons_in_pylon, dict):
                        if "dummy" not in value_from_dict(weapons_in_pylon, 'blk', ''):
                            wp = create_weapon_details(weapons_in_pylon['blk'])
                            if wp:
                                final_preset.weapons.append(wp)
                elif isinstance(pylon_guns, list):
                    for weapon in pylon_guns:
                        if weapon.get('name') == weapon_of_preset.get('preset'):
                            pylon_weapon = value_from_dict(weapon, 'Weapon')
                            if isinstance(pylon_weapon, dict) and ("dummy" not in value_from_dict(pylon_weapon, 'blk', '')):
                                wp = create_weapon_details(pylon_weapon['blk'])
                                if wp:
                                    final_preset.weapons.append(wp)
                            elif isinstance(pylon_weapon, list):
                                for w in pylon_weapon:
                                    if "dummy" not in value_from_dict(w, 'blk', ''):
                                        wp = create_weapon_details(w['blk'])
                                        if wp:
                                            final_preset.weapons.append(wp)
                else:
                    cLogger.warning("Error while creating: " + preset.get('name', 'unknown'))

            final_preset.weapons = group_and_increment(final_preset.weapons, 'name')
            final_presets.append(copy.deepcopy(final_preset))

    else:
        for preset in presets:
            blk = value_from_dict(preset, 'blk')
            if not blk:
                continue
            preset_data = fetch_json(get_guns_url(blk))

            if '_default' not in blk.lower() and 'empty' not in blk.lower() and preset_data.get('Weapon') is not None:
                final_preset = Preset()
                name_regex = re.findall(r'.*\/(.*).blk', blk)
                final_preset.name = name_regex[0] if name_regex else blk
                weapons = value_from_dict(preset_data, 'Weapon')

                if not isinstance(weapons, list):
                    w_blk = value_from_dict(preset_data.get('Weapon', {}), 'blk', '')
                    if "dummy" not in w_blk:
                        wp = create_weapon_details(w_blk)
                        if wp:
                            final_preset.weapons.append(wp)
                else:
                    for weapon in weapons:
                        w_blk = value_from_dict(weapon, 'blk', '')
                        if "dummy" not in w_blk:
                            wp = create_weapon_details(w_blk)
                            if wp:
                                final_preset.weapons.append(wp)

                final_preset.weapons = group_and_increment(final_preset.weapons, 'name')
                final_presets.append(copy.deepcopy(final_preset))

    return final_presets


def create_customizable_presets(v_details: dict, has_offensive_weapons: bool) -> CustomizablePreset:
    """Create customizable preset pylons and loads for modern aircraft.

    Args:
        v_details: Vehicle details dictionary
        has_offensive_weapons: Whether the vehicle has fixed offensive weapons
    Returns:
        CustomizablePreset: Custom preset structure
    """
    weapon_slots = value_from_dict(v_details, 'WeaponSlots', {})

    customizable_preset = CustomizablePreset()
    customizable_preset.max_load = value_from_dict(weapon_slots, 'maxloadMass', 0)
    customizable_preset.max_load_left_wing = value_from_dict(weapon_slots, 'maxloadMassLeftConsoles', 0)
    customizable_preset.max_load_right_wing = value_from_dict(weapon_slots, 'maxloadMassRightConsoles', 0)
    customizable_preset.max_disbalance = value_from_dict(weapon_slots, 'maxDisbalance', 0)

    weapon_slot: list = value_from_dict(weapon_slots, 'WeaponSlot', [])
    if not isinstance(weapon_slot, list):
        weapon_slot = [weapon_slot] if weapon_slot else []

    target_slots = weapon_slot[1:] if (has_offensive_weapons and len(weapon_slot) > 1) else weapon_slot

    for slot in target_slots:
        pylon = Pylon()
        pylon.index = value_from_dict(slot, 'index', 1)
        pylon.used_for_disbalance = not value_from_dict(slot, 'notUseforDisbalanceCalculation', False)

        available_weapons = value_from_dict(slot, 'WeaponPreset', [])
        if isinstance(available_weapons, dict):
            available_weapons = [available_weapons]

        for weapon_object in available_weapons:
            weapons = value_from_dict(weapon_object, 'Weapon')
            if isinstance(weapons, dict):
                weapons = [weapons]

            if weapons is not None:
                for weapon in weapons:
                    blk_path = weapon.get('blk', '')
                    if "dummy_weapon" not in blk_path:
                        wp = create_weapon_details(blk_path)
                        if wp:
                            pylon.selectable_weapons.append(wp)

        pylon.selectable_weapons = group_and_increment(pylon.selectable_weapons, 'name')
        customizable_preset.pylons.append(copy.deepcopy(pylon))

    customizable_preset.pylons.sort(key=lambda x: x.index)
    return customizable_preset
