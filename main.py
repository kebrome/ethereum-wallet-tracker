import argparse
from src.tracker import WalletTracker


def main():
    parser = argparse.ArgumentParser(
        description="Fetch and summarize recent Ethereum wallet transactions."
    )
    parser.add_argument("address", help="Ethereum address (0x + 40 hexadecimal characters)")
    parser.add_argument("--db", default="data/wallets.sqlite3", help="SQLite database path")
    args = parser.parse_args()

    tracker = WalletTracker(db_path=args.db)
    try:
        transactions = tracker.fetch_transactions(args.address)
        saved = tracker.save_transactions(args.address, transactions)
        print(f"Fetched {len(transactions)} transaction(s); stored/updated {saved}.")
        tracker.print_summary(args.address)
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
