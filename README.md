# Ethereum Wallet Transaction Tracker

A Python command-line utility for retrieving recent public Ethereum wallet transactions from Blockscout, validating and normalizing the response, storing records in SQLite, and summarizing wallet activity.

## Capabilities

- Validate Ethereum wallet addresses.
- Retrieve the latest page of normal transactions from the public Blockscout API.
- Normalize transaction hashes, addresses, timestamps, and ETH values.
- Convert values from Wei to ETH using Python's `Decimal`.
- Persist transaction records in SQLite, using transaction hashes to avoid duplicate rows.
- Summarize incoming and outgoing transaction counts and ETH values.
- Run unit tests without making live API requests.

## Technology

- Python 3.10+
- Ethereum public transaction data
- Blockscout API
- SQLite
- Python standard library

No third-party Python packages or API key are required.

## Run

From the repository root:

```bash
python main.py 0x0000000000000000000000000000000000000000
```

Replace the example address with the public Ethereum address you want to inspect.

To choose a different SQLite database file:

```bash
python main.py 0x0000000000000000000000000000000000000000 --db data/wallets.sqlite3
```

A live lookup requires an internet connection and availability of the public Blockscout API.

## Run tests

```bash
python -m unittest discover -s tests -v
```

The tests cover address validation, Wei-to-ETH conversion, database persistence, duplicate handling, and wallet summaries. They use local test data and do not require network access.

## Data model

The `transactions` table stores:

- Transaction hash and wallet address
- Block number and timestamp
- Sender and recipient addresses
- Value in Wei and ETH
- Transaction status

## Scope and limitations

The tracker retrieves the latest page of normal transactions returned by Blockscout. It does not currently paginate through a wallet's complete history or include token transfers, internal transactions, NFT activity, or gas-fee calculations. API availability and rate limits are outside the application's control.

The tool only reads public blockchain data. It never asks for private keys or seed phrases and cannot sign or send transactions.
