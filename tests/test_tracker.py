import tempfile
import unittest
from pathlib import Path

from src.tracker import WalletTracker, validate_address, wei_to_eth

ADDRESS = "0x0000000000000000000000000000000000000001"
OTHER = "0x0000000000000000000000000000000000000002"


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.tracker = WalletTracker(Path(self.temp_dir.name) / "test.sqlite3")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_address_validation(self):
        self.assertEqual(validate_address(ADDRESS.upper().replace("0X", "0x")), ADDRESS)
        with self.assertRaises(ValueError):
            validate_address("bad-address")

    def test_wei_conversion(self):
        self.assertEqual(wei_to_eth("1000000000000000000"), "1")
        self.assertEqual(wei_to_eth("500000000000000000"), "0.5")
        with self.assertRaises(ValueError):
            wei_to_eth("-1")

    def test_database_and_summary(self):
        records = [
            {"tx_hash":"0xabc","from_address":OTHER,"to_address":ADDRESS,
             "block_number":100,"timestamp":"2026-01-01T00:00:00+00:00",
             "value_wei":"1000000000000000000","value_eth":"1","status":"ok"},
            {"tx_hash":"0xdef","from_address":ADDRESS,"to_address":OTHER,
             "block_number":101,"timestamp":"2026-01-02T00:00:00+00:00",
             "value_wei":"250000000000000000","value_eth":"0.25","status":"ok"}
        ]
        self.assertEqual(self.tracker.save_transactions(ADDRESS, records), 2)
        self.assertEqual(self.tracker.save_transactions(ADDRESS, records), 2)
        summary = self.tracker.get_summary(ADDRESS)
        self.assertEqual(summary["total"], 2)
        self.assertEqual(summary["incoming"], 1)
        self.assertEqual(summary["outgoing"], 1)
        self.assertEqual(summary["received_eth"], "1")
        self.assertEqual(summary["sent_eth"], "0.25")
        self.assertEqual(summary["latest"]["tx_hash"], "0xdef")


if __name__ == "__main__":
    unittest.main()
