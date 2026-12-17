"""FileHandler: JSON persistence for the fuel station system.

Handles reading/writing JSON files, automatic folder/file creation,
backups before updates, corrupted/missing file handling and data
consistency. Uses only the Python standard library.
"""

import json
import os
import shutil
from datetime import datetime


class FileHandler:
    """Manages JSON storage for shifts, sales and tanks."""

    def __init__(self, base_dir=None):
        if base_dir is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            base_dir = os.path.join(os.path.dirname(base_dir), "data")
        self.base_dir = os.path.abspath(base_dir)
        self.shifts_file = os.path.join(self.base_dir, "shifts.json")
        self.sales_file = os.path.join(self.base_dir, "sales.json")
        self.tanks_file = os.path.join(self.base_dir, "tanks.json")
        self.settings_file = os.path.join(self.base_dir, "settings.json")
        self._ensure_structure()

    def _ensure_structure(self):
        """Create the data folder and empty JSON files if missing."""
        os.makedirs(self.base_dir, exist_ok=True)
        for path in (self.shifts_file, self.sales_file, self.tanks_file,
                     self.settings_file):
            if not os.path.exists(path):
                self._write_json(path, [] if path != self.settings_file else {})

    @staticmethod
    def _read_json(path):
        """Read JSON from a file. Returns [] if missing/corrupt."""
        if not os.path.exists(path):
            return []
        try:
            with open(path, "r", encoding="utf-8") as fh:
                content = fh.read().strip()
                if not content:
                    return []
                data = json.loads(content)
                if not isinstance(data, list):
                    return []
                return data
        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            return []

    @staticmethod
    def _write_json(path, data):
        """Atomically write JSON data to a file."""
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=4, ensure_ascii=False)
        os.replace(tmp_path, path)

    def _backup(self, path):
        """Create a timestamped backup of a file before an update."""
        if not os.path.exists(path):
            return None
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = path + ".bak.%s" % stamp
        shutil.copy2(path, backup_path)
        return backup_path

    # ------------------------------------------------------------------ #
    # Shifts
    # ------------------------------------------------------------------ #
    def load_shifts(self):
        return self._read_json(self.shifts_file)

    def save_shifts(self, shifts):
        self._backup(self.shifts_file)
        self._write_json(self.shifts_file, shifts)

    def append_shift(self, shift_dict):
        shifts = self.load_shifts()
        shifts.append(shift_dict)
        self._backup(self.shifts_file)
        self._write_json(self.shifts_file, shifts)

    # ------------------------------------------------------------------ #
    # Sales
    # ------------------------------------------------------------------ #
    def load_sales(self):
        return self._read_json(self.sales_file)

    def save_sales(self, sales):
        self._backup(self.sales_file)
        self._write_json(self.sales_file, sales)

    def append_sale(self, sale_dict):
        sales = self.load_sales()
        sales.append(sale_dict)
        self._backup(self.sales_file)
        self._write_json(self.sales_file, sale_dict and sales)

    # ------------------------------------------------------------------ #
    # Tanks
    # ------------------------------------------------------------------ #
    def load_tanks(self):
        return self._read_json(self.tanks_file)

    def save_tanks(self, tanks):
        self._backup(self.tanks_file)
        self._write_json(self.tanks_file, tanks)

    def upsert_tank(self, tank_dict):
        """Insert or update a tank record by (fuel_type, date)."""
        tanks = self.load_tanks()
        key = (tank_dict.get("fuel_type"), tank_dict.get("date"))
        for i, t in enumerate(tanks):
            if (t.get("fuel_type"), t.get("date")) == key:
                tanks[i] = tank_dict
                self._backup(self.tanks_file)
                self._write_json(self.tanks_file, tanks)
                return tank_dict
        tanks.append(tank_dict)
        self._backup(self.tanks_file)
        self._write_json(self.tanks_file, tanks)
        return tank_dict

    # ------------------------------------------------------------------ #
    # Settings
    # ------------------------------------------------------------------ #
    def load_settings(self):
        data = self._read_json(self.settings_file)
        if isinstance(data, dict):
            return data
        return {}

    def save_settings(self, settings):
        self._backup(self.settings_file)
        self._write_json(self.settings_file, settings)
