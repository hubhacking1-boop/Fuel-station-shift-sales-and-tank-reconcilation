"""Seed synthetic data into the fuel station JSON files.

Populates shifts, sales and tanks with a realistic multi-shift,
multi-day workflow so every module displays data when the app opens.
"""

import json
import os
import sys
from datetime import datetime

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT_DIR)

from backend.models import Shift, Sale, Tank  # noqa: E402
from backend.file_handler import FileHandler  # noqa: E402

DATA_DIR = os.path.join(ROOT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

fh = FileHandler(DATA_DIR)

# Clear existing data
fh.save_shifts([])
fh.save_sales([])
fh.save_tanks([])

now = datetime.now().isoformat()

# ---- Shifts (with fixed IDs so sales can reference them) ----
shift_specs = [
    ("SH001", "2026-12-10", "Morning", "John Doe", "Closed"),
    ("SH002", "2026-12-10", "Evening", "Ali Khan", "Closed"),
    ("SH003", "2026-12-10", "Night", "Sara Ahmed", "Closed"),
    ("SH004", "2026-12-11", "Morning", "John Doe", "Open"),
    ("SH005", "2026-12-11", "Evening", "Ali Khan", "Open"),
]
shifts = []
for sid, date, stype, emp, status in shift_specs:
    s = Shift(
        shift_id=sid,
        shift_type=stype,
        employee_name=emp,
        date=date,
        status=status,
        created_at=now,
        closed_at=now if status == "Closed" else None,
    )
    shifts.append(s.to_dict())
fh.save_shifts(shifts)

# ---- Sales (reference fixed shift IDs) ----
sales_specs = [
    ("SH001", "Petrol", 120.0, 265.0, "2026-12-10"),
    ("SH001", "Diesel", 80.0, 220.0, "2026-12-10"),
    ("SH002", "Petrol", 95.0, 265.0, "2026-12-10"),
    ("SH002", "Diesel", 60.0, 220.0, "2026-12-10"),
    ("SH003", "Petrol", 40.0, 265.0, "2026-12-10"),
    ("SH004", "Petrol", 150.0, 270.0, "2026-12-11"),
    ("SH004", "Diesel", 100.0, 225.0, "2026-12-11"),
    ("SH005", "Petrol", 110.0, 270.0, "2026-12-11"),
]
sales = []
for i, (sid, fuel, liters, price, date) in enumerate(sales_specs):
    total = round(liters * price, 2)
    sale = Sale(
        sale_id="SL%03d" % (i + 1),
        shift_id=sid,
        fuel_type=fuel,
        liters=liters,
        price_per_liter=price,
        total_sales=total,
        date=date,
        timestamp=now,
    )
    sales.append(sale.to_dict())
fh.save_sales(sales)

# ---- Tanks ----
tank_specs = [
    ("Petrol", "2026-12-10", 5000.0, 2000.0, 255.0, 4245.0),
    ("Diesel", "2026-12-10", 3000.0, 1000.0, 140.0, 3850.0),
    ("Petrol", "2026-12-11", 4245.0, 1500.0, 260.0, None),
    ("Diesel", "2026-12-11", 3850.0, 800.0, 160.0, None),
]
tanks = []
for i, (fuel, date, opening, received, sold, actual) in enumerate(tank_specs):
    t = Tank(
        tank_id="TK%03d" % (i + 1),
        fuel_type=fuel,
        date=date,
        opening_stock=opening,
        fuel_received=received,
        fuel_sold=sold,
        actual_closing_stock=actual,
        updated_at=now,
    )
    tanks.append(t.to_dict())
fh.save_tanks(tanks)

print("Synthetic data seeded successfully.")
print("Shifts: %d, Sales: %d, Tanks: %d" % (len(shifts), len(sales), len(tanks)))
