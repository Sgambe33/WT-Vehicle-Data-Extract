import os
from utils.constants import URL_VROMFS
from utils.simple_functions import fetch_json

# NATO/IEEE frequency band designation mapping:
# Band 0: A (< 250 MHz), Band 1: B (250-500 MHz), Band 2: C (500-1000 MHz),
# Band 3: D (1-2 GHz), Band 4: E (2-3 GHz), Band 5: F (3-4 GHz),
# Band 6: G (4-6 GHz), Band 7: H (6-8 GHz), Band 8: I (8-10 GHz),
# Band 9: J (10-20 GHz), Band 10: K (20-40 GHz), Band 11: L (40-60 GHz), Band 12: M (60-100 GHz)
NATO_BANDS = {
    0: 'A', 1: 'B', 2: 'C', 3: 'D', 4: 'E', 5: 'F',
    6: 'G', 7: 'H', 8: 'I', 9: 'J', 10: 'K', 11: 'L', 12: 'M'
}


def create_vehicle_sensors(v_details: dict) -> tuple[list[dict], dict | None, dict | None, bool, bool]:
    """Extract sensor systems (Radars, RWR, IRST, MAW, LWS) for a vehicle.

    Args:
        v_details (dict): Raw vehicle definition dictionary
    Returns:
        tuple: (radars: list[dict], rwr: dict|None, irst: dict|None, has_maw: bool, has_lws: bool)
    """
    sensors_block = v_details.get('sensors')
    if not sensors_block:
        return [], None, None, False, False

    sensor_list = sensors_block.get('sensor', [])
    if isinstance(sensor_list, dict):
        sensor_list = [sensor_list]

    radars: list[dict] = []
    rwr: dict | None = None
    irst: dict | None = None
    has_maw: bool = False
    has_lws: bool = False

    for s in sensor_list:
        blk_path = s.get('blk') if isinstance(s, dict) else s
        if not blk_path or not isinstance(blk_path, str):
            continue

        if not blk_path.endswith('.blk') and not blk_path.endswith('.blkx'):
            blk_path += '.blkx'
        elif blk_path.endswith('.blk'):
            blk_path += 'x'

        sensor_file_path = f"{URL_VROMFS}{blk_path.lower()}"
        s_data = fetch_json(sensor_file_path)
        if not s_data:
            continue

        stype = s_data.get('type')
        sname = s_data.get('name')
        base_name = os.path.basename(blk_path).replace('.blkx', '').replace('.blk', '')

        if stype == 'radar':
            if sname == 'Auto tracker' or 'tracker' in blk_path.lower():
                if not irst:
                    irst = {'name': sname or 'Auto Tracker'}
            else:
                patterns = list(s_data.get('scanPatterns', {}).keys()) if isinstance(s_data.get('scanPatterns'), dict) else []
                signals = list(s_data.get('signals', {}).keys()) if isinstance(s_data.get('signals'), dict) else []
                radar_obj = {
                    'name': sname or base_name,
                    'scan_patterns': patterns,
                    'signals': signals
                }
                if radar_obj not in radars:
                    radars.append(radar_obj)
        elif stype == 'rwr':
            if not rwr:
                # Extract NATO frequency bands from boolean flags (band0..band14)
                bands = []
                for b_idx in range(15):
                    if s_data.get(f'band{b_idx}') is True:
                        bands.append(NATO_BANDS.get(b_idx, str(b_idx)))

                # Extract threat group names if present
                groups_raw = s_data.get('groups', {}).get('group', [])
                if isinstance(groups_raw, dict):
                    groups_raw = [groups_raw]
                threat_groups = []
                for g in groups_raw:
                    if isinstance(g, dict) and g.get('name') and g['name'] not in threat_groups:
                        threat_groups.append(g['name'])

                rwr = {
                    'name': sname or base_name,
                    'bands': bands,
                    'detect_launch': bool(s_data.get('detectLaunch', False)),
                    'detect_tracking': bool(s_data.get('detectTracking', False)),
                    'threat_groups': threat_groups
                }
        elif stype in ('lws', 'lds'):
            has_lws = True
        elif stype == 'mlws':
            has_maw = True
        elif stype == 'opticAtgSensor':
            if not irst:
                irst = {'name': sname or 'IRST'}

    return radars, rwr, irst, has_maw, has_lws
