"""FuelManager: core business logic for the fuel station system.

Coordinates Shift, Sale and Tank objects through FileHandler. All
calculations live here; the frontend only calls these methods.
"""

import os
import csv
import uuid
from datetime import datetime

from .models import Shift, Sale, Tank
from .file_handler import FileHandler

FUEL_TYPES = ("Petrol", "Diesel")

DEFAULT_SETTINGS = {
    "station_name": "City Fuel Station",
    "station_id": "ST-04",
    "currency": "PKR",
    "fuel_prices": {"Petrol": 265.0, "Diesel": 220.0},
    "tank_capacities": {"Petrol": 8000.0, "Diesel": 8000.0},
    "low_stock_threshold": 1000.0,
    "manager_name": "Manager",
    "users": {"admin": {"password": "admin123", "role": "admin"}},
}


class FuelManagerError(Exception):
    """Raised for business-rule violations."""


class FuelManager:
    """High-level manager for shifts, sales, tanks and reconciliation."""

    def __init__(self, data_dir=None):
        self.file_handler = FileHandler(data_dir)
        self._shifts_cache = None
        self._sales_cache = None
        self._tanks_cache = None
        self._load_all()

    # ------------------------------------------------------------------ #
    # Internal loading / saving
    # ------------------------------------------------------------------ #
    def _load_all(self):
        self._shifts_cache = [Shift.from_dict(d) for d in
                              self.file_handler.load_shifts()]
        self._sales_cache = [Sale.from_dict(d) for d in
                             self.file_handler.load_sales()]
        self._tanks_cache = [Tank.from_dict(d) for d in
                             self.file_handler.load_tanks()]

    def _persist(self):
        self.file_handler.save_shifts([s.to_dict() for s in self._shifts_cache])
        self.file_handler.save_sales([s.to_dict() for s in self._sales_cache])
        self.file_handler.save_tanks([t.to_dict() for t in self._tanks_cache])

    # ------------------------------------------------------------------ #
    # Settings
    # ------------------------------------------------------------------ #
    def get_settings(self):
        stored = self.file_handler.load_settings()
        settings = dict(DEFAULT_SETTINGS)
        settings.update(stored)
        return settings

    def update_settings(self, **kwargs):
        settings = self.get_settings()
        settings.update(kwargs)
        self.file_handler.save_settings(settings)
        return settings

    # ------------------------------------------------------------------ #
    # Authentication
    # ------------------------------------------------------------------ #
    def authenticate(self, username, password):
        """Validate username/password against stored users.

        Returns the user dict on success, None on failure.
        """
        settings = self.get_settings()
        users = settings.get("users", {})
        user = users.get(username)
        if not user:
            return None
        if user.get("password") != password:
            return None
        return user

    def get_users(self):
        """Return the stored users mapping."""
        return self.get_settings().get("users", {})

    def add_user(self, username, password, role="operator"):
        """Add a new user."""
        settings = self.get_settings()
        users = settings.get("users", {})
        if not username or not username.strip():
            raise FuelManagerError("Username is required.")
        if username in users:
            raise FuelManagerError("User %s already exists." % username)
        if not password:
            raise FuelManagerError("Password is required.")
        users[username.strip()] = {"password": password, "role": role}
        self.update_settings(users=users)
        return users[username.strip()]

    def update_user(self, username, password=None, role=None):
        """Update an existing user's password or role."""
        settings = self.get_settings()
        users = settings.get("users", {})
        if username not in users:
            raise FuelManagerError("User %s not found." % username)
        if password is not None:
            if not password:
                raise FuelManagerError("Password cannot be empty.")
            users[username]["password"] = password
        if role is not None:
            users[username]["role"] = role
        self.update_settings(users=users)
        return users[username]

    def delete_user(self, username):
        """Delete a user. Cannot delete the last user."""
        settings = self.get_settings()
        users = settings.get("users", {})
        if username not in users:
            raise FuelManagerError("User %s not found." % username)
        if len(users) <= 1:
            raise FuelManagerError("Cannot delete the last user.")
        del users[username]
        self.update_settings(users=users)

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _new_id():
        return uuid.uuid4().hex[:12]

    @staticmethod
    def _now():
        return datetime.now().isoformat()

    @staticmethod
    def _today():
        return datetime.now().strftime("%Y-%m-%d")

    def _find_shift(self, shift_id):
        for s in self._shifts_cache:
            if s.shift_id == shift_id:
                return s
        return None

    def _find_tank(self, fuel_type, date):
        for t in self._tanks_cache:
            if t.fuel_type == fuel_type and t.date == date:
                return t
        return None

    def _sales_for_shift(self, shift_id):
        return [s for s in self._sales_cache if s.shift_id == shift_id]

    def _sales_for_date(self, date):
        return [s for s in self._sales_cache if s.date == date]

    def _validate_nonnegative(self, value, name):
        try:
            value = float(value)
        except (TypeError, ValueError):
            raise FuelManagerError("%s must be a number." % name)
        if value < 0:
            raise FuelManagerError("%s cannot be negative." % name)
        return value

    # ------------------------------------------------------------------ #
    # Shifts
    # ------------------------------------------------------------------ #
    def create_shift(self, shift_type, employee_name, date):
        if shift_type not in Shift.VALID_TYPES:
            raise FuelManagerError("Invalid shift type.")
        if not employee_name or not employee_name.strip():
            raise FuelManagerError("Employee name is required.")
        if not date:
            raise FuelManagerError("Date is required.")
        try:
            datetime.strptime(date, "%Y-%m-%d")
        except ValueError:
            raise FuelManagerError("Invalid date format. Use YYYY-MM-DD.")
        shift_id = self._new_id()
        shift = Shift(
            shift_id=shift_id,
            shift_type=shift_type,
            employee_name=employee_name.strip(),
            date=date,
            status="Open",
            opening_stock=None,
            fuel_received=None,
            fuel_sold=None,
            actual_closing_stock=None,
            created_at=self._now(),
        )
        errors = shift.validate()
        if errors:
            raise FuelManagerError("; ".join(errors))
        self._shifts_cache.append(shift)
        self.file_handler.append_shift(shift.to_dict())
        return shift.to_dict()

    def get_shifts(self, include_closed=True):
        result = [s.to_dict() for s in self._shifts_cache]
        if not include_closed:
            result = [s for s in result if s["status"] == "Open"]
        return result

    def get_shift(self, shift_id):
        shift = self._find_shift(shift_id)
        if shift is None:
            raise FuelManagerError("Shift not found.")
        return shift.to_dict()

    def close_shift(self, shift_id):
        shift = self._find_shift(shift_id)
        if shift is None:
            raise FuelManagerError("Shift not found.")
        if shift.is_closed:
            raise FuelManagerError("Shift %s is already closed." % shift_id)
        shift.close()
        self.file_handler.save_shifts([s.to_dict() for s in self._shifts_cache])
        return shift.to_dict()

    # ------------------------------------------------------------------ #
    # Tank stock
    # ------------------------------------------------------------------ #
    def set_opening_stock(self, fuel_type, date, opening_stock):
        if fuel_type not in FUEL_TYPES:
            raise FuelManagerError("Invalid fuel type.")
        opening_stock = self._validate_nonnegative(opening_stock, "Opening stock")
        if not date:
            raise FuelManagerError("Date is required.")
        tank = self._find_tank(fuel_type, date)
        if tank is None:
            tank = Tank(
                tank_id=self._new_id(),
                fuel_type=fuel_type,
                date=date,
                opening_stock=opening_stock,
                fuel_received=0.0,
                fuel_sold=0.0,
                actual_closing_stock=None,
                updated_at=self._now(),
            )
        else:
            tank.opening_stock = opening_stock
            tank.updated_at = self._now()
        self.file_handler.upsert_tank(tank.to_dict())
        self._load_all()
        return tank.to_dict()

    def receive_fuel(self, fuel_type, date, amount):
        if fuel_type not in FUEL_TYPES:
            raise FuelManagerError("Invalid fuel type.")
        amount = self._validate_nonnegative(amount, "Fuel received")
        tank = self._find_tank(fuel_type, date)
        if tank is None:
            raise FuelManagerError(
                "No tank record found for %s on %s. Set opening stock first."
                % (fuel_type, date))
        tank.record_received(amount)
        self.file_handler.upsert_tank(tank.to_dict())
        self._load_all()
        return tank.to_dict()

    # ------------------------------------------------------------------ #
    # Sales
    # ------------------------------------------------------------------ #
    def record_sale(self, shift_id, fuel_type, liters, price_per_liter, date):
        shift = self._find_shift(shift_id)
        if shift is None:
            raise FuelManagerError("Shift not found.")
        if shift.is_closed:
            raise FuelManagerError(
                "Cannot record sale on closed shift %s." % shift_id)
        if fuel_type not in FUEL_TYPES:
            raise FuelManagerError("Invalid fuel type.")
        liters = self._validate_nonnegative(liters, "Liters")
        if liters <= 0:
            raise FuelManagerError("Liters must be greater than zero.")
        price_per_liter = self._validate_nonnegative(price_per_liter,
                                                     "Price per liter")
        if not date:
            raise FuelManagerError("Date is required.")

        # Prevent selling more than available tank stock for the day.
        tank = self._find_tank(fuel_type, date)
        if tank is None:
            raise FuelManagerError(
                "No tank record for %s on %s. Set opening stock first."
                % (fuel_type, date))
        if tank.available_stock < liters:
            raise FuelManagerError(
                "Insufficient tank stock for %s on %s. Available: %.2f L, "
                "requested: %.2f L." % (fuel_type, date, tank.available_stock,
                                        liters))

        total_sales = round(liters * price_per_liter, 2)
        sale_id = self._new_id()
        sale = Sale(
            sale_id=sale_id,
            shift_id=shift_id,
            fuel_type=fuel_type,
            liters=liters,
            price_per_liter=price_per_liter,
            total_sales=total_sales,
            date=date,
            timestamp=self._now(),
        )
        errors = sale.validate()
        if errors:
            raise FuelManagerError("; ".join(errors))

        tank.record_sold(liters)
        self._sales_cache.append(sale)
        self.file_handler.append_sale(sale.to_dict())
        self.file_handler.upsert_tank(tank.to_dict())
        self._load_all()
        return sale.to_dict()

    def get_sales(self):
        return [s.to_dict() for s in self._sales_cache]

    def get_sales_for_shift(self, shift_id):
        return [s.to_dict() for s in self._sales_for_shift(shift_id)]

    # ------------------------------------------------------------------ #
    # Reconciliation
    # ------------------------------------------------------------------ #
    def reconcile(self, fuel_type, date, actual_closing_stock):
        if fuel_type not in FUEL_TYPES:
            raise FuelManagerError("Invalid fuel type.")
        tank = self._find_tank(fuel_type, date)
        if tank is None:
            raise FuelManagerError(
                "No tank record for %s on %s." % (fuel_type, date))
        actual_closing_stock = self._validate_nonnegative(
            actual_closing_stock, "Actual closing stock")
        result = tank.reconciliation(actual_closing_stock)
        self.file_handler.upsert_tank(tank.to_dict())
        self._load_all()
        return result

    def get_tank(self, fuel_type, date):
        tank = self._find_tank(fuel_type, date)
        if tank is None:
            return None
        return tank.to_dict()

    def get_all_tanks(self):
        return [t.to_dict() for t in self._tanks_cache]

    # ------------------------------------------------------------------ #
    # Dashboard / summaries
    # ------------------------------------------------------------------ #
    def dashboard(self):
        total_sales = round(sum(s.total_sales for s in self._sales_cache), 2)
        total_fuel_sold = round(sum(s.liters for s in self._sales_cache), 2)
        total_shifts = len(self._shifts_cache)
        open_shifts = sum(1 for s in self._shifts_cache if s.is_open)
        closed_shifts = sum(1 for s in self._shifts_cache if s.is_closed)

        settings = self.get_settings()
        capacities = settings.get("tank_capacities", {})
        low_threshold = settings.get("low_stock_threshold", 1000.0)

        # Current tank stock per fuel type (latest date)
        current_stock = {}
        tank_details = {}
        alerts = []
        for fuel in FUEL_TYPES:
            dated = [t for t in self._tanks_cache if t.fuel_type == fuel]
            if dated:
                latest = max(dated, key=lambda t: t.date)
                avail = round(latest.available_stock, 2)
                current_stock[fuel] = avail
                cap = float(capacities.get(fuel, 8000.0))
                pct = round((avail / cap) * 100, 1) if cap > 0 else 0.0
                tank_details[fuel] = {
                    "current": avail,
                    "capacity": cap,
                    "percent": pct,
                    "expected": round(latest.expected_closing_stock, 2),
                    "actual": latest.actual_closing_stock,
                }
                if avail < low_threshold:
                    alerts.append({
                        "fuel_type": fuel,
                        "level": "critical" if avail < low_threshold * 0.5
                                 else "low",
                        "current": avail,
                        "threshold": low_threshold,
                    })
            else:
                current_stock[fuel] = 0.0
                tank_details[fuel] = {
                    "current": 0.0, "capacity": float(capacities.get(fuel, 8000.0)),
                    "percent": 0.0, "expected": 0.0, "actual": None,
                }
                alerts.append({
                    "fuel_type": fuel,
                    "level": "critical",
                    "current": 0.0,
                    "threshold": low_threshold,
                })

        recent = sorted(self._sales_cache, key=lambda s: s.timestamp,
                        reverse=True)[:10]
        recent_activities = [
            {
                "type": "Sale",
                "fuel_type": s.fuel_type,
                "liters": s.liters,
                "total_sales": s.total_sales,
                "date": s.date,
                "timestamp": s.timestamp,
                "shift_id": s.shift_id,
                "status": "Completed",
            } for s in recent
        ]

        today_sales, prev_sales, change, change_pct = self.sales_trend()
        reconciliation = self.reconciliation_summary()

        return {
            "total_sales": total_sales,
            "total_fuel_sold": total_fuel_sold,
            "total_shifts": total_shifts,
            "open_shifts": open_shifts,
            "closed_shifts": closed_shifts,
            "current_stock": current_stock,
            "tank_details": tank_details,
            "alerts": alerts,
            "alert_count": len(alerts),
            "recent_activities": recent_activities,
            "settings": settings,
            "sales_trend": {
                "today": today_sales,
                "previous": prev_sales,
                "change": change,
                "change_pct": change_pct,
            },
            "reconciliation": reconciliation,
        }

    def get_alerts(self):
        return self.dashboard()["alerts"]

    def sales_trend(self):
        """Compute day-over-day total sales change from actual records.

        Returns (today_sales, previous_day_sales, change_amount, change_pct).
        """
        from datetime import date, timedelta
        all_dates = sorted({s.date for s in self._sales_cache})
        if not all_dates:
            return 0.0, 0.0, 0.0, 0.0
        today = all_dates[-1]
        today_sales = round(sum(s.total_sales for s in self._sales_cache
                                if s.date == today), 2)
        # Find the previous distinct date with sales
        prev_dates = [d for d in all_dates if d < today]
        if not prev_dates:
            return today_sales, 0.0, today_sales, 100.0
        prev = prev_dates[-1]
        prev_sales = round(sum(s.total_sales for s in self._sales_cache
                               if s.date == prev), 2)
        change = round(today_sales - prev_sales, 2)
        change_pct = round((change / prev_sales) * 100, 1) if prev_sales else 0.0
        return today_sales, prev_sales, change, change_pct

    def reconciliation_summary(self):
        """Latest reconciliation result per fuel type."""
        summary = {}
        for fuel in FUEL_TYPES:
            dated = [t for t in self._tanks_cache if t.fuel_type == fuel
                     and t.actual_closing_stock is not None]
            if dated:
                latest = max(dated, key=lambda t: t.date)
                diff = round(latest.actual_closing_stock -
                             latest.expected_closing_stock, 2)
                if diff == 0:
                    status = "Balanced"
                elif diff > 0:
                    status = "Excess"
                else:
                    status = "Shortage"
                summary[fuel] = {
                    "date": latest.date,
                    "expected": round(latest.expected_closing_stock, 2),
                    "actual": round(latest.actual_closing_stock, 2),
                    "difference": diff,
                    "status": status,
                }
            else:
                summary[fuel] = None
        return summary

    def shift_summary(self, shift_id):
        shift = self._find_shift(shift_id)
        if shift is None:
            raise FuelManagerError("Shift not found.")
        sales = self._sales_for_shift(shift_id)
        total_sales = round(sum(s.total_sales for s in sales), 2)
        total_liters = round(sum(s.liters for s in sales), 2)
        petrol_liters = round(sum(s.liters for s in sales
                                  if s.fuel_type == "Petrol"), 2)
        diesel_liters = round(sum(s.liters for s in sales
                                  if s.fuel_type == "Diesel"), 2)
        petrol_sales = round(sum(s.total_sales for s in sales
                                 if s.fuel_type == "Petrol"), 2)
        diesel_sales = round(sum(s.total_sales for s in sales
                                 if s.fuel_type == "Diesel"), 2)
        return {
            "shift": shift.to_dict(),
            "total_sales": total_sales,
            "total_liters": total_liters,
            "petrol_liters": petrol_liters,
            "diesel_liters": diesel_liters,
            "petrol_sales": petrol_sales,
            "diesel_sales": diesel_sales,
            "transaction_count": len(sales),
            "transactions": [s.to_dict() for s in sales],
        }

    def daily_summary(self, date):
        sales = self._sales_for_date(date)
        total_sales = round(sum(s.total_sales for s in sales), 2)
        total_liters = round(sum(s.liters for s in sales), 2)
        petrol_liters = round(sum(s.liters for s in sales
                                  if s.fuel_type == "Petrol"), 2)
        diesel_liters = round(sum(s.liters for s in sales
                                  if s.fuel_type == "Diesel"), 2)
        petrol_sales = round(sum(s.total_sales for s in sales
                                 if s.fuel_type == "Petrol"), 2)
        diesel_sales = round(sum(s.total_sales for s in sales
                                 if s.fuel_type == "Diesel"), 2)
        return {
            "date": date,
            "total_sales": total_sales,
            "total_liters": total_liters,
            "petrol_liters": petrol_liters,
            "diesel_liters": diesel_liters,
            "petrol_sales": petrol_sales,
            "diesel_sales": diesel_sales,
            "transaction_count": len(sales),
            "transactions": [s.to_dict() for s in sales],
        }

    def all_daily_summaries(self):
        dates = sorted({s.date for s in self._sales_cache})
        return [self.daily_summary(d) for d in dates]

    # ------------------------------------------------------------------ #
    # CSV reports
    # ------------------------------------------------------------------ #
    def export_sales_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow([
                "Sale ID", "Shift ID", "Fuel Type", "Liters",
                "Price Per Liter", "Total Sales", "Date", "Timestamp"])
            for s in self._sales_cache:
                writer.writerow([
                    s.sale_id, s.shift_id, s.fuel_type, s.liters,
                    s.price_per_liter, s.total_sales, s.date, s.timestamp])
        return path

    def export_tanks_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow([
                "Tank ID", "Fuel Type", "Date", "Opening Stock",
                "Fuel Received", "Fuel Sold", "Expected Closing Stock",
                "Actual Closing Stock", "Difference", "Status", "Updated At"])
            for t in self._tanks_cache:
                actual = t.actual_closing_stock if t.actual_closing_stock is not None else ""
                diff = ""
                status = ""
                if actual != "":
                    diff = round(t.actual_closing_stock -
                                 t.expected_closing_stock, 2)
                    if diff == 0:
                        status = "Balanced"
                    elif diff > 0:
                        status = "Excess"
                    else:
                        status = "Shortage"
                writer.writerow([
                    t.tank_id, t.fuel_type, t.date, t.opening_stock,
                    t.fuel_received, t.fuel_sold, t.expected_closing_stock,
                    actual, diff, status, t.updated_at])
        return path

    def export_shift_summary_csv(self, path):
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow([
                "Shift ID", "Type", "Employee", "Date", "Status",
                "Total Sales", "Total Liters", "Petrol Liters",
                "Diesel Liters", "Petrol Sales", "Diesel Sales",
                "Transaction Count"])
            for s in self._shifts_cache:
                summary = self.shift_summary(s.shift_id)
                writer.writerow([
                    s.shift_id, s.shift_type, s.employee_name, s.date,
                    s.status, summary["total_sales"], summary["total_liters"],
                    summary["petrol_liters"], summary["diesel_liters"],
                    summary["petrol_sales"], summary["diesel_sales"],
                    summary["transaction_count"]])
        return path
