# Fuel Station Shift Sales & Tank Reconciliation

A complete, offline Python desktop application for managing fuel station
shift sales and reconciling fuel tank stock. Built with Tkinter (GUI),
Python classes (backend), JSON (data storage) and CSV (reports).

## Real-World Problem

Fuel stations need to track how much fuel is sold during each shift,
calculate total sales revenue, and reconcile the physical tank stock
against the expected stock. Without a system, stations face fuel
shortage/excess, lost revenue, and inaccurate records. This application
solves that by recording shifts, sales, tank movements and performing
automatic reconciliation.

## Project Objectives

- Accurately calculate total fuel sold and total sales per shift/day.
- Compute expected and actual closing tank stock.
- Detect fuel shortage or excess through reconciliation.
- Store all data persistently in JSON files (offline, no database).
- Export reports to CSV.
- Provide an attractive, beginner-friendly desktop interface.

## Features

1. Dashboard — total sales, total fuel sold, total shifts, current tank
   stock, recent activities.
2. Shift Management — create shifts (Morning/Evening/Night), assign an
   employee, pick a date, view and close shifts.
3. Fuel Sales — record Petrol/Diesel sales with liters and price per
   liter; total sales calculated automatically. Prevents selling more
   fuel than available tank stock.
4. Tank Management — set opening stock, record fuel received, track fuel
   sold, view expected vs actual closing stock.
5. Tank Reconciliation — difference = actual - expected; shows Balanced,
   Shortage or Excess.
6. Reports — export sales, tank and shift-summary reports to CSV.
7. Persistent storage — data survives application restarts via JSON.

## Architecture

```
Fuel_Station_Project/
  frontend/   app.py          Tkinter GUI
  backend/    fuel_manager.py Business logic (FuelManager)
  backend/    file_handler.py JSON persistence (FileHandler)
  backend/    models.py       Shift, Sale, Tank classes
  data/       shifts.json, sales.json, tanks.json
  reports/    CSV export location
  tests/      Automated unittest suite
  main.py     Application entry point
  setup.bat   One-time setup
  run.bat     Launch the application
```

Backend → FileHandler → JSON files. Frontend calls FuelManager methods only;
no business logic lives inside GUI button functions.

## OOP Concepts

- **Classes and Objects**: Shift, Sale, Tank, FuelManager, FileHandler.
- **Constructors**: each class initializes instance variables in `__init__`.
- **Encapsulation**: private attributes (e.g. `_shift_id`) exposed through
  `@property` getters.
- **Properties**: `is_open`, `is_closed`, `expected_closing_stock`,
  `available_stock`, `sale_id`, `tank_id`.
- **`__str__` / `__repr__`**: readable string representation of each model.
- **Exception handling**: `FuelManagerError` for business-rule violations;
  `ValueError` for invalid tank operations.
- **Serialization**: `to_dict()` / `from_dict()` for JSON storage.

## Important Formulas

- Total Sales = Liters Sold × Price Per Liter
- Expected Closing Stock = Opening Stock + Fuel Received − Fuel Sold
- Difference = Actual Closing Stock − Expected Closing Stock
  - 0 → Balanced
  - > 0 → Excess
  - < 0 → Shortage

## JSON File Handling

- Missing folders and JSON files are created automatically on startup.
- Existing records load when the application starts.
- Records are saved/updated safely with atomic writes.
- A timestamped backup is created before every important update.
- Corrupted or missing JSON files are handled gracefully (treated as empty).
- Data persists after closing and reopening the application.

## Installation

Requirements: Python 3.8+ (includes tkinter). No external libraries.

1. Open the project folder in Visual Studio Code.
2. Run `setup.bat` once (creates directories and data files).
3. Run `run.bat` to launch the application.

Or run directly:

```
python main.py
```

## Testing

An automated test suite (Python `unittest`) covers:

- Backend unit tests: FuelManager, FileHandler, Shift, Sale, Tank.
- Calculation tests: total sales, fuel quantities, expected/actual closing
  stock, shortage, excess, daily and shift-wise totals.
- File handling tests: JSON creation, save/load, update, missing files,
  corrupted JSON, backups.
- Integration tests: frontend-backend communication, sales updating tank
  stock, reconciliation using sales data, dashboard reflecting saved data,
  CSV reports.
- GUI smoke tests.
- Real-world scenario test: complete shift workflow end-to-end.
- Error tests: empty inputs, negative values, invalid prices/dates,
  insufficient stock, closed-shift operations.

Run the tests:

```
python tests/run_tests.py
```

A `TEST_REPORT.md` is generated after the run showing total, passed and
failed tests.

## Business Rules Enforced

- Sales are linked to their correct shift.
- Petrol and Diesel stock tracked separately.
- Cannot sell more fuel than available tank stock.
- Cannot record sales on a closed shift.
- Invalid inputs are rejected before saving.
- No accidental overwriting of previous records.
- Record IDs and timestamps for every transaction.
