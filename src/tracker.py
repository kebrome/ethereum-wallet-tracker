import json
import re
import sqlite3
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

API_BASE = "https://eth.blockscout.com/api/v2/addresses"
WEI_PER_ETH = Decimal("1000000000000000000")


def validate_address(address: str) -> str:
    address = address.strip()
    if not re.fullmatch(r"0x[a-fA-F0-9]{40}", address):
        raise ValueError("Invalid Ethereum address: expected 0x followed by 40 hexadecimal characters.")
    return address.lower()


def wei_to_eth(value_wei: str) -> str:
    try:
        amount = Decimal(value_wei)
    except Exception as exc:
        raise ValueError("Transaction value is not a valid integer.") from exc
    if amount < 0 or amount != amount.to_integral_value():
        raise ValueError("Transaction value must be a non-negative integer.")
    return format(amount / WEI_PER_ETH, "f")


class WalletTracker:
    def __init__(self, db_path="data/wallets.sqlite3", timeout=20):
        self.db_path = Path(db_path)
        self.timeout = timeout
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_schema()

    def _connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _create_schema(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS transactions (
                    tx_hash TEXT PRIMARY KEY,
                    wallet_address TEXT NOT NULL,
                    block_number INTEGER,
                    timestamp TEXT,
                    from_address TEXT NOT NULL,
                    to_address TEXT,
                    value_wei TEXT NOT NULL,
                    value_eth TEXT NOT NULL,
                    status TEXT
                )
            """)
            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_transactions_wallet
                ON transactions(wallet_address)
            """)

    def fetch_transactions(self, address: str):
        address = validate_address(address)
        url = f"{API_BASE}/{urllib.parse.quote(address)}/transactions"
        request = urllib.request.Request(
            url,
            headers={"Accept": "application/json", "User-Agent": "ethereum-wallet-tracker/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"Could not retrieve transactions from Blockscout: {exc}") from exc

        if not isinstance(payload, dict) or not isinstance(payload.get("items"), list):
            raise RuntimeError("Unexpected API response: transaction list was not found.")

        transactions = []
        for item in payload["items"]:
            tx_hash = item.get("hash")
            from_address = (item.get("from") or {}).get("hash")
            to_address = (item.get("to") or {}).get("hash")
            try:
                value_wei = str(int(item.get("value", "0")))
                value_eth = wei_to_eth(value_wei)
            except (TypeError, ValueError):
                continue
            if not tx_hash or not from_address:
                continue

            timestamp = item.get("timestamp")
            if timestamp:
                try:
                    timestamp = datetime.fromisoformat(
                        timestamp.replace("Z", "+00:00")
                    ).astimezone(timezone.utc).isoformat()
                except (ValueError, AttributeError):
                    timestamp = str(timestamp)

            transactions.append({
                "tx_hash": tx_hash.lower(),
                "wallet_address": address,
                "block_number": item.get("block_number"),
                "timestamp": timestamp,
                "from_address": from_address.lower(),
                "to_address": to_address.lower() if to_address else None,
                "value_wei": value_wei,
                "value_eth": value_eth,
                "status": item.get("status")
            })
        return transactions

    def save_transactions(self, address: str, transactions):
        address = validate_address(address)
        with self._connect() as connection:
            for tx in transactions:
                connection.execute("""
                    INSERT INTO transactions (
                        tx_hash, wallet_address, block_number, timestamp,
                        from_address, to_address, value_wei, value_eth, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(tx_hash) DO UPDATE SET
                        wallet_address=excluded.wallet_address,
                        block_number=excluded.block_number,
                        timestamp=excluded.timestamp,
                        from_address=excluded.from_address,
                        to_address=excluded.to_address,
                        value_wei=excluded.value_wei,
                        value_eth=excluded.value_eth,
                        status=excluded.status
                """, (
                    tx["tx_hash"], address, tx.get("block_number"), tx.get("timestamp"),
                    tx["from_address"], tx.get("to_address"), tx["value_wei"],
                    tx["value_eth"], tx.get("status")
                ))
        return len(transactions)

    def get_summary(self, address: str):
        address = validate_address(address)
        with self._connect() as connection:
            rows = connection.execute("""
                SELECT
                    COUNT(*) AS total,
                    SUM(CASE WHEN lower(from_address) = ? THEN 1 ELSE 0 END) AS outgoing,
                    SUM(CASE WHEN lower(to_address) = ? THEN 1 ELSE 0 END) AS incoming,
                    SUM(CASE WHEN lower(from_address) = ? THEN CAST(value_wei AS NUMERIC) ELSE 0 END) AS sent_wei,
                    SUM(CASE WHEN lower(to_address) = ? THEN CAST(value_wei AS NUMERIC) ELSE 0 END) AS received_wei
                FROM transactions WHERE wallet_address = ?
            """, (address, address, address, address, address)).fetchone()
            latest = connection.execute("""
                SELECT tx_hash, timestamp, value_eth FROM transactions
                WHERE wallet_address = ?
                ORDER BY block_number DESC, timestamp DESC LIMIT 1
            """, (address,)).fetchone()

        return {
            "total": rows["total"] or 0,
            "outgoing": rows["outgoing"] or 0,
            "incoming": rows["incoming"] or 0,
            "sent_eth": format(Decimal(str(rows["sent_wei"] or 0)) / WEI_PER_ETH, "f"),
            "received_eth": format(Decimal(str(rows["received_wei"] or 0)) / WEI_PER_ETH, "f"),
            "latest": dict(latest) if latest else None
        }

    def print_summary(self, address: str):
        summary = self.get_summary(address)
        print("\nWallet activity summary")
        print("-----------------------")
        print(f"Wallet:          {validate_address(address)}")
        print(f"Transactions:    {summary['total']}")
        print(f"Incoming:        {summary['incoming']}")
        print(f"Outgoing:        {summary['outgoing']}")
        print(f"ETH received:    {summary['received_eth']}")
        print(f"ETH sent:        {summary['sent_eth']}")
        if summary["latest"]:
            print(f"Latest tx hash:  {summary['latest']['tx_hash']}")
            print(f"Latest timestamp: {summary['latest']['timestamp'] or 'Unknown'}")
        else:
            print("Latest tx:       None stored")
