"""Automated test suite for the Fuel Station Shift Sales & Tank Reconciliation system.

Covers backend unit tests, calculation tests, file handling tests,
integration tests, error tests and a real-world scenario test.
Runs headlessly using a temporary data directory so real data is never touched.
"""

import csv
import json
import os
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.models import Shift, Sale, Tank  # noqa: E402
from backend.file_handler import FileHandler  # noqa: E402
from backend.fuel_manager import FuelManager, FuelManagerError  # noqa: E402


class TestShift(unittest.TestCase):
    def test_create_and_str(self):
        s = Shift("s1", "Morning", "John", "2026-12-01")
        self.assertEqual(s.shift_id, "s1")
        self.assertEqual(s.shift_type, "Morning")
        self.assertTrue(s.is_open)
        self.assertFalse(s.is_closed)
        self.assertIn("Morning", str(s))

    def test_validation_errors(self):
        s = Shift("s1", "Invalid", "", "2026-12-01")
        errors = s.validate()
        self.assertTrue(any("shift type" in e for e in errors))
        self.assertTrue(any("Employee name" in e for e in errors))

    def test_close_twice(self):
        s = Shift("s1", "Morning", "John", "2026-12-01")
        s.close()
        with self.assertRaises(ValueError):
            s.close()

    def test_to_from_dict(self):
        s = Shift("s1", "Night", "Jane", "2026-12-02", status="Closed")
        d = s.to_dict()
        s2 = Shift.from_dict(d)
        self.assertEqual(s2.shift_id, s.shift_id)
        self.assertEqual(s2.status, "Closed")


class TestSale(unittest.TestCase):
    def test_total_calculation(self):
        sale = Sale("a1", "sh1", "Petrol", 10.0, 100.0, 1000.0, "2026-12-01")
        self.assertEqual(sale.total_sales, 1000.0)

    def test_validation_negative_liters(self):
        sale = Sale("a1", "sh1", "Diesel", -5.0, 100.0, -500.0, "2026-12-01")
        errors = sale.validate()
        self.assertTrue(any("Liters" in e for e in errors))

    def test_validation_total_mismatch(self):
        sale = Sale("a1", "sh1", "Petrol", 10.0, 100.0, 999.0, "2026-12-01")
        errors = sale.validate()
        self.assertTrue(any("mismatch" in e for e in errors))


class TestTank(unittest.TestCase):
    def test_expected_closing(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=1000.0,
                 fuel_received=500.0, fuel_sold=300.0)
        self.assertEqual(t.expected_closing_stock, 1200.0)
        self.assertEqual(t.available_stock, 1200.0)

    def test_record_sold_insufficient(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=100.0,
                 fuel_received=0.0, fuel_sold=0.0)
        with self.assertRaises(ValueError):
            t.record_sold(200.0)

    def test_record_sold_ok(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=100.0,
                 fuel_received=0.0, fuel_sold=0.0)
        t.record_sold(60.0)
        self.assertEqual(t.fuel_sold, 60.0)
        self.assertEqual(t.available_stock, 40.0)

    def test_reconciliation_balanced(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=1000.0,
                 fuel_received=0.0, fuel_sold=300.0)
        res = t.reconciliation(700.0)
        self.assertEqual(res["status"], "Balanced")
        self.assertEqual(res["difference"], 0.0)

    def test_reconciliation_shortage(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=1000.0,
                 fuel_received=0.0, fuel_sold=300.0)
        res = t.reconciliation(650.0)
        self.assertEqual(res["status"], "Shortage")
        self.assertEqual(res["difference"], -50.0)

    def test_reconciliation_excess(self):
        t = Tank("t1", "Petrol", "2026-12-01", opening_stock=1000.0,
                 fuel_received=0.0, fuel_sold=300.0)
        res = t.reconciliation(750.0)
        self.assertEqual(res["status"], "Excess")
        self.assertEqual(res["difference"], 50.0)


class TestFileHandler(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.fh = FileHandler(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_files_created(self):
        self.assertTrue(os.path.exists(self.fh.shifts_file))
        self.assertTrue(os.path.exists(self.fh.sales_file))
        self.assertTrue(os.path.exists(self.fh.tanks_file))

    def test_save_and_load_shifts(self):
        self.fh.save_shifts([{"shift_id": "s1", "shift_type": "Morning"}])
        data = self.fh.load_shifts()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["shift_id"], "s1")

    def test_append_shift(self):
        self.fh.append_shift({"shift_id": "s1"})
        self.fh.append_shift({"shift_id": "s2"})
        data = self.fh.load_shifts()
        self.assertEqual(len(data), 2)

    def test_upsert_tank(self):
        self.fh.upsert_tank({"tank_id": "t1", "fuel_type": "Petrol",
                             "date": "2026-12-01", "opening_stock": 100.0})
        self.fh.upsert_tank({"tank_id": "t1", "fuel_type": "Petrol",
                             "date": "2026-12-01", "opening_stock": 200.0})
        data = self.fh.load_tanks()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["opening_stock"], 200.0)

    def test_backup_created(self):
        self.fh.save_shifts([{"a": 1}])
        self.fh.save_shifts([{"a": 2}])
        backups = [f for f in os.listdir(self.fh.base_dir) if ".bak" in f]
        self.assertTrue(len(backups) >= 1)

    def test_corrupted_json_handled_gracefully(self):
        with open(self.fh.shifts_file, "w", encoding="utf-8") as fh:
            fh.write("{not valid json")
        data = self.fh.load_shifts()
        self.assertEqual(data, [])

    def test_missing_file_handled_gracefully(self):
        os.remove(self.fh.sales_file)
        data = self.fh.load_sales()
        self.assertEqual(data, [])


class TestFuelManager(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mgr = FuelManager(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_create_shift(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.assertEqual(shift["employee_name"], "John")
        self.assertEqual(shift["status"], "Open")

    def test_create_shift_invalid(self):
        with self.assertRaises(FuelManagerError):
            self.mgr.create_shift("Invalid", "", "bad-date")

    def test_closed_shift_prevents_sale(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.close_shift(shift["shift_id"])
        with self.assertRaises(FuelManagerError):
            self.mgr.record_sale(shift["shift_id"], "Petrol", 10.0, 100.0,
                                 "2026-12-01")

    def test_insufficient_stock_prevents_sale(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 5.0)
        with self.assertRaises(FuelManagerError):
            self.mgr.record_sale(shift["shift_id"], "Petrol", 100.0, 100.0,
                                 "2026-12-01")

    def test_sale_updates_tank_stock(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.record_sale(shift["shift_id"], "Petrol", 100.0, 100.0,
                             "2026-12-01")
        tank = self.mgr.get_tank("Petrol", "2026-12-01")
        self.assertEqual(tank["fuel_sold"], 100.0)
        self.assertEqual(tank["available_stock"] if "available_stock" in tank
                         else tank["expected_closing_stock"], 900.0)

    def test_dashboard(self):
        self.mgr.create_shift("Morning", "John", "2026-12-01")
        d = self.mgr.dashboard()
        self.assertEqual(d["total_shifts"], 1)
        self.assertEqual(d["total_sales"], 0.0)

    def test_shift_summary(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.record_sale(shift["shift_id"], "Petrol", 50.0, 100.0,
                             "2026-12-01")
        summary = self.mgr.shift_summary(shift["shift_id"])
        self.assertEqual(summary["total_sales"], 5000.0)
        self.assertEqual(summary["total_liters"], 50.0)

    def test_daily_summary(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.set_opening_stock("Diesel", "2026-12-01", 1000.0)
        self.mgr.record_sale(shift["shift_id"], "Petrol", 30.0, 100.0,
                             "2026-12-01")
        self.mgr.record_sale(shift["shift_id"], "Diesel", 20.0, 150.0,
                             "2026-12-01")
        d = self.mgr.daily_summary("2026-12-01")
        self.assertEqual(d["total_sales"], 6000.0)
        self.assertEqual(d["petrol_liters"], 30.0)
        self.assertEqual(d["diesel_liters"], 20.0)

    def test_reconciliation_flow(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.record_sale(shift["shift_id"], "Petrol", 300.0, 100.0,
                             "2026-12-01")
        res = self.mgr.reconcile("Petrol", "2026-12-01", 650.0)
        self.assertEqual(res["expected_closing_stock"], 700.0)
        self.assertEqual(res["actual_closing_stock"], 650.0)
        self.assertEqual(res["difference"], -50.0)
        self.assertEqual(res["status"], "Shortage")

    def test_csv_export(self):
        path = os.path.join(self.tmp.name, "sales.csv")
        self.mgr.export_sales_csv(path)
        self.assertTrue(os.path.exists(path))
        with open(path, newline="", encoding="utf-8") as fh:
            reader = csv.reader(fh)
            header = next(reader)
            self.assertIn("Sale ID", header)

    def test_persistence_after_reload(self):
        self.mgr.create_shift("Morning", "John", "2026-12-01")
        mgr2 = FuelManager(self.tmp.name)
        self.assertEqual(len(mgr2.get_shifts()), 1)


class TestIntegration(unittest.TestCase):
    def test_frontend_backend_communication(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            mgr = FuelManager(tmp.name)
            shift = mgr.create_shift("Evening", "Ali", "2026-12-01")
            mgr.set_opening_stock("Diesel", "2026-12-01", 2000.0)
            mgr.record_sale(shift["shift_id"], "Diesel", 100.0, 150.0,
                            "2026-12-01")
            res = mgr.reconcile("Diesel", "2026-12-01", 1850.0)
            self.assertEqual(res["status"], "Shortage")
        finally:
            tmp.cleanup()

    def test_dashboard_reflects_saved_data(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            mgr = FuelManager(tmp.name)
            mgr.create_shift("Morning", "John", "2026-12-01")
            d = mgr.dashboard()
            self.assertEqual(d["total_shifts"], 1)
        finally:
            tmp.cleanup()


class TestRealWorldScenario(unittest.TestCase):
    def test_complete_workflow(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            mgr = FuelManager(tmp.name)
            # 1. Create shift
            shift = mgr.create_shift("Morning", "John", "2026-12-01")
            self.assertEqual(shift["status"], "Open")
            # 2. Opening stock
            mgr.set_opening_stock("Petrol", "2026-12-01", 5000.0)
            mgr.set_opening_stock("Diesel", "2026-12-01", 3000.0)
            # 3. Fuel delivery
            mgr.receive_fuel("Petrol", "2026-12-01", 2000.0)
            # 4. Multiple sales
            mgr.record_sale(shift["shift_id"], "Petrol", 500.0, 100.0,
                            "2026-12-01")
            mgr.record_sale(shift["shift_id"], "Diesel", 300.0, 150.0,
                            "2026-12-01")
            # 5. Expected closing
            tank = mgr.get_tank("Petrol", "2026-12-01")
            self.assertEqual(tank["expected_closing_stock"], 6500.0)
            # 6. Actual closing
            # 7. Reconciliation
            res = mgr.reconcile("Petrol", "2026-12-01", 6400.0)
            self.assertEqual(res["status"], "Shortage")
            # 8. Shift report
            summary = mgr.shift_summary(shift["shift_id"])
            self.assertEqual(summary["total_sales"], 95000.0)
            # 9. Reopen
            mgr2 = FuelManager(tmp.name)
            self.assertEqual(len(mgr2.get_shifts()), 1)
            self.assertEqual(len(mgr2.get_sales()), 2)
            tank2 = mgr2.get_tank("Petrol", "2026-12-01")
            self.assertEqual(tank2["fuel_sold"], 500.0)
        finally:
            tmp.cleanup()


class TestErrors(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.mgr = FuelManager(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_negative_values(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 100.0)
        with self.assertRaises((FuelManagerError, ValueError)):
            self.mgr.record_sale(shift["shift_id"], "Petrol", -10.0, 100.0,
                                 "2026-12-01")

    def test_invalid_date(self):
        with self.assertRaises(FuelManagerError):
            self.mgr.create_shift("Morning", "John", "not-a-date")

    def test_duplicate_invalid_shift(self):
        # empty employee
        with self.assertRaises(FuelManagerError):
            self.mgr.create_shift("Morning", "   ", "2026-12-01")

    def test_invalid_operation_on_closed_shift(self):
        shift = self.mgr.create_shift("Morning", "John", "2026-12-01")
        self.mgr.set_opening_stock("Petrol", "2026-12-01", 1000.0)
        self.mgr.close_shift(shift["shift_id"])
        with self.assertRaises(FuelManagerError):
            self.mgr.close_shift(shift["shift_id"])


if __name__ == "__main__":
    unittest.main()
