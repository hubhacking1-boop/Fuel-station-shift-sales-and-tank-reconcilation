"""Data models for the Fuel Station Shift Sales and Tank Reconciliation system.

This module defines the core business entities: Shift, Sale and Tank.
It uses plain Python classes with encapsulation (private attributes,
properties), constructors, string representations and basic validation.
"""

import uuid
from datetime import datetime


class Shift:
    """Represents a single fuel station shift (Morning / Evening / Night)."""

    VALID_TYPES = ("Morning", "Evening", "Night")
    VALID_STATUSES = ("Open", "Closed")

    def __init__(self, shift_id, shift_type, employee_name, date, status="Open",
                 opening_stock=None, fuel_received=None, fuel_sold=None,
                 actual_closing_stock=None, created_at=None, closed_at=None):
        self._shift_id = shift_id
        self.shift_type = shift_type
        self.employee_name = employee_name
        self.date = date
        self.status = status
        self.opening_stock = opening_stock  # dict {fuel_type: liters} or None
        self.fuel_received = fuel_received  # dict {fuel_type: liters} or None
        self.fuel_sold = fuel_sold  # dict {fuel_type: liters} or None
        self.actual_closing_stock = actual_closing_stock  # dict or None
        self.created_at = created_at or datetime.now().isoformat()
        self.closed_at = closed_at

    # ------------------------------------------------------------------ #
    # Encapsulation
    # ------------------------------------------------------------------ #
    @property
    def shift_id(self):
        return self._shift_id

    @property
    def is_open(self):
        return self.status == "Open"

    @property
    def is_closed(self):
        return self.status == "Closed"

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    def validate(self):
        errors = []
        if self.shift_type not in self.VALID_TYPES:
            errors.append("Invalid shift type: %s" % self.shift_type)
        if not self.employee_name or not self.employee_name.strip():
            errors.append("Employee name is required")
        if self.status not in self.VALID_STATUSES:
            errors.append("Invalid shift status: %s" % self.status)
        return errors

    def close(self):
        if self.is_closed:
            raise ValueError("Shift %s is already closed." % self.shift_id)
        self.status = "Closed"
        self.closed_at = datetime.now().isoformat()

    def to_dict(self):
        return {
            "shift_id": self.shift_id,
            "shift_type": self.shift_type,
            "employee_name": self.employee_name,
            "date": self.date,
            "status": self.status,
            "opening_stock": self.opening_stock,
            "fuel_received": self.fuel_received,
            "fuel_sold": self.fuel_sold,
            "actual_closing_stock": self.actual_closing_stock,
            "created_at": self.created_at,
            "closed_at": self.closed_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            shift_id=data.get("shift_id"),
            shift_type=data.get("shift_type"),
            employee_name=data.get("employee_name"),
            date=data.get("date"),
            status=data.get("status", "Open"),
            opening_stock=data.get("opening_stock"),
            fuel_received=data.get("fuel_received"),
            fuel_sold=data.get("fuel_sold"),
            actual_closing_stock=data.get("actual_closing_stock"),
            created_at=data.get("created_at"),
            closed_at=data.get("closed_at"),
        )

    def __str__(self):
        return "Shift(id=%s, type=%s, employee=%s, date=%s, status=%s)" % (
            self.shift_id, self.shift_type, self.employee_name, self.date,
            self.status)

    def __repr__(self):
        return self.__str__()


class Sale:
    """Represents a single fuel sale transaction."""

    VALID_FUEL_TYPES = ("Petrol", "Diesel")

    def __init__(self, sale_id, shift_id, fuel_type, liters, price_per_liter,
                 total_sales, date, timestamp=None):
        self._sale_id = sale_id
        self.shift_id = shift_id
        self.fuel_type = fuel_type
        self.liters = liters
        self.price_per_liter = price_per_liter
        self.total_sales = total_sales
        self.date = date
        self.timestamp = timestamp or datetime.now().isoformat()

    @property
    def sale_id(self):
        return self._sale_id

    def validate(self):
        errors = []
        if self.fuel_type not in self.VALID_FUEL_TYPES:
            errors.append("Invalid fuel type: %s" % self.fuel_type)
        if self.liters is None or self.liters <= 0:
            errors.append("Liters must be a positive number")
        if self.price_per_liter is None or self.price_per_liter < 0:
            errors.append("Price per liter must be zero or greater")
        expected = round(self.liters * self.price_per_liter, 2)
        if abs(self.total_sales - expected) > 0.01:
            errors.append("Total sales mismatch: expected %.2f, got %.2f" % (
                expected, self.total_sales))
        return errors

    def to_dict(self):
        return {
            "sale_id": self.sale_id,
            "shift_id": self.shift_id,
            "fuel_type": self.fuel_type,
            "liters": self.liters,
            "price_per_liter": self.price_per_liter,
            "total_sales": self.total_sales,
            "date": self.date,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            sale_id=data.get("sale_id"),
            shift_id=data.get("shift_id"),
            fuel_type=data.get("fuel_type"),
            liters=data.get("liters"),
            price_per_liter=data.get("price_per_liter"),
            total_sales=data.get("total_sales"),
            date=data.get("date"),
            timestamp=data.get("timestamp"),
        )

    def __str__(self):
        return ("Sale(id=%s, shift=%s, fuel=%s, liters=%.2f, price=%.2f, "
                "total=%.2f)") % (
                    self.sale_id, self.shift_id, self.fuel_type, self.liters,
                    self.price_per_liter, self.total_sales)

    def __repr__(self):
        return self.__str__()


class Tank:
    """Represents tank stock for a single fuel type on a given date."""

    VALID_FUEL_TYPES = ("Petrol", "Diesel")

    def __init__(self, tank_id, fuel_type, date, opening_stock=0.0,
                 fuel_received=0.0, fuel_sold=0.0, actual_closing_stock=None,
                 updated_at=None):
        self._tank_id = tank_id
        self.fuel_type = fuel_type
        self.date = date
        self.opening_stock = opening_stock
        self.fuel_received = fuel_received
        self.fuel_sold = fuel_sold
        self.actual_closing_stock = actual_closing_stock
        self.updated_at = updated_at or datetime.now().isoformat()

    @property
    def tank_id(self):
        return self._tank_id

    @property
    def expected_closing_stock(self):
        return round(self.opening_stock + self.fuel_received - self.fuel_sold, 2)

    def validate(self):
        errors = []
        if self.fuel_type not in self.VALID_FUEL_TYPES:
            errors.append("Invalid fuel type: %s" % self.fuel_type)
        if self.opening_stock is None or self.opening_stock < 0:
            errors.append("Opening stock must be zero or greater")
        if self.fuel_received is None or self.fuel_received < 0:
            errors.append("Fuel received must be zero or greater")
        if self.fuel_sold is None or self.fuel_sold < 0:
            errors.append("Fuel sold must be zero or greater")
        return errors

    def record_received(self, amount):
        if amount < 0:
            raise ValueError("Fuel received cannot be negative.")
        self.fuel_received = round(self.fuel_received + amount, 2)
        self.updated_at = datetime.now().isoformat()

    def record_sold(self, amount):
        if amount < 0:
            raise ValueError("Fuel sold cannot be negative.")
        if self.available_stock < amount:
            raise ValueError(
                "Insufficient tank stock. Available: %.2f, requested: %.2f" % (
                    self.available_stock, amount))
        self.fuel_sold = round(self.fuel_sold + amount, 2)
        self.updated_at = datetime.now().isoformat()

    @property
    def available_stock(self):
        return round(self.opening_stock + self.fuel_received - self.fuel_sold, 2)

    def reconciliation(self, actual_closing_stock):
        if actual_closing_stock is None:
            raise ValueError("Actual closing stock is required.")
        self.actual_closing_stock = round(actual_closing_stock, 2)
        self.updated_at = datetime.now().isoformat()
        difference = round(self.actual_closing_stock - self.expected_closing_stock, 2)
        if difference == 0:
            status = "Balanced"
        elif difference > 0:
            status = "Excess"
        else:
            status = "Shortage"
        return {
            "fuel_type": self.fuel_type,
            "date": self.date,
            "opening_stock": self.opening_stock,
            "fuel_received": self.fuel_received,
            "fuel_sold": self.fuel_sold,
            "expected_closing_stock": self.expected_closing_stock,
            "actual_closing_stock": self.actual_closing_stock,
            "difference": difference,
            "status": status,
        }

    def to_dict(self):
        return {
            "tank_id": self.tank_id,
            "fuel_type": self.fuel_type,
            "date": self.date,
            "opening_stock": self.opening_stock,
            "fuel_received": self.fuel_received,
            "fuel_sold": self.fuel_sold,
            "expected_closing_stock": self.expected_closing_stock,
            "available_stock": self.available_stock,
            "actual_closing_stock": self.actual_closing_stock,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            tank_id=data.get("tank_id"),
            fuel_type=data.get("fuel_type"),
            date=data.get("date"),
            opening_stock=data.get("opening_stock", 0.0),
            fuel_received=data.get("fuel_received", 0.0),
            fuel_sold=data.get("fuel_sold", 0.0),
            actual_closing_stock=data.get("actual_closing_stock"),
            updated_at=data.get("updated_at"),
        )

    def __str__(self):
        return ("Tank(id=%s, fuel=%s, date=%s, opening=%.2f, received=%.2f, "
                "sold=%.2f, expected=%.2f)") % (
                    self.tank_id, self.fuel_type, self.date,
                    self.opening_stock, self.fuel_received, self.fuel_sold,
                    self.expected_closing_stock)

    def __repr__(self):
        return self.__str__()
