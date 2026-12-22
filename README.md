# Ethereum Wallet Transaction Tracker

A small Python CLI that retrieves recent public transactions for an Ethereum wallet, validates the response, stores records in SQLite, and reports basic activity.

## Features
- Uses the public Blockscout Ethereum API; no API key required.
- Validates Ethereum addresses and transaction values.
- Stores transactions in SQLite with transaction hashes as unique keys.
- Reports incoming/outgoing counts and ETH totals.
- Includes unit tests with no live API dependency.

## Requirements
Python 3.10+ and an internet connection for live lookups. No third-party packages.

## Run
```bash
python main.py 0x0000000000000000000000000000000000000000
```
Replace the zero address with a wallet address you want to inspect.

Choose a database file:
```bash
python main.py 0x0000000000000000000000000000000000000000 --db data/wallets.sqlite3
```

## Tests
```bash
python -m unittest discover -s tests -v
```

## Scope and limitations
The tool fetches the latest page of normal transactions returned by Blockscout; it does not scan complete wallet history. It does not currently include token transfers, internal transactions, NFT activity, or gas-fee calculations. Public API availability and rate limits are outside this project's control.

Ethereum addresses and transaction history are public. The program never requests private keys or seed phrases and cannot send transactions.