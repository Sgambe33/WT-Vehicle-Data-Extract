import json
from peewee import chunked
from playhouse.shortcuts import model_to_dict
from tqdm import tqdm
from dotenv import load_dotenv
from utils.constants import COUNTRIES
from utils.custom_logging import cLogger
from .models import db, Vehicle, VehicleOld

load_dotenv()


def _parse_version(version: str) -> tuple[int, int]:
    parts = (version or "").split('.')
    result = []
    for part in parts[:2]:
        try:
            result.append(int(part))
        except ValueError:
            result.append(0)
    while len(result) < 2:
        result.append(0)
    return result[0], result[1]


def _normalize(value):
    """Canonical form for comparison: lists sorted, integral floats as int (so order and 5 vs 5.0 are ignored)."""
    if isinstance(value, dict):
        return {k: _normalize(v) for k, v in value.items()}
    if isinstance(value, list):
        return sorted((_normalize(v) for v in value), key=lambda x: json.dumps(x, sort_keys=True))
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return value


def update_db(verbose: bool = False):
    existing = {v.identifier: v for v in Vehicle.select()}
    for country in COUNTRIES:
        cLogger.info(f'Updating {country}')
        for vehicle_category in ['Aircrafts', 'Tanks', 'Ships']:
            try:
                with open(f'nations/{country}/{country}Final{vehicle_category}.json', 'r') as file:
                    vehicles_data = json.load(file)
                    new_vehicles = []
                    with db.atomic():
                        for vehicle_data in tqdm(vehicles_data):
                            current_version = vehicle_data.pop('version')

                            db_vehicle = existing.get(vehicle_data['identifier'])
                            if db_vehicle is None:
                                vehicle_data["version"] = current_version
                                new_vehicles.append(vehicle_data)
                                continue

                            db_vehicle_dict = model_to_dict(db_vehicle)
                            db_version = db_vehicle_dict.pop('version')

                            if _normalize(db_vehicle_dict) != _normalize(vehicle_data):

                                if _parse_version(current_version) > _parse_version(db_version):
                                    # Put old vehicle in VehicleOld table
                                    db_vehicle_dict['version'] = db_version
                                    VehicleOld.create(**db_vehicle_dict)
                                    db_vehicle.delete_instance()

                                    # Save the new vehicle in Vehicle table
                                    vehicle_data["version"] = current_version
                                    new_vehicles.append(vehicle_data)
                                else:
                                    # update the db vehicle with new data (does not affect old vehicles table)
                                    if verbose:
                                        cLogger.info(f'{vehicle_data["identifier"]} version updated: {db_version} --> {current_version}')
                                    for key, value in vehicle_data.items():
                                        setattr(db_vehicle, key, value)
                                    db_vehicle.version = current_version
                                    db_vehicle.save()
                            else:
                                db_vehicle.version = current_version
                                db_vehicle.save()

                        for vehicles in chunked(new_vehicles, 100):
                            Vehicle.insert_many(vehicles).execute()
            except FileNotFoundError:
                pass
