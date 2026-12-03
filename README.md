# Payments Ledger

> A double-entry ledger with idempotent transfers, for learning how payment systems avoid double charges.

![Language](https://img.shields.io/badge/Python-3776AB) ![Tests](https://img.shields.io/badge/tests-passing-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue)

![Project cover](docs/images/cover.png)

## About
Payment APIs get retried, and retries must not move money twice. This ledger records every transfer as two entries, requires an idempotency key, and serializes writers inside SQLite so two concurrent spends cannot both pass the balance check.

## Features
- Applies a transfer once and replays safely when the same key is retried.
- Rejects a reused key with different arguments.
- Refuses overdrafts without writing anything.
- Verifies that all entries net to zero and every transfer has two entries.

## Gallery
<table>
  <tr>
    <td width="50%"><img src="docs/images/gallery-1.png" alt="Idempotent transfers and overdraft protection" /><br /><sub>Idempotent transfers and overdraft protection</sub></td>
    <td width="50%"><img src="docs/images/gallery-2.png" alt="A 5-thread race cannot overdraw an account" /><br /><sub>A 5-thread race cannot overdraw an account</sub></td>
  </tr>
</table>

## Tech Stack
| Layer | Technology |
|---|---|
| Language | Python (standard library only) |
| Database | SQLite |
| Tools | unittest |

## Getting Started

### Prerequisites
- Python 3.10+ (tested on 3.15)

### Installation
~~~bash
git clone https://github.com/alaapjoshi/ledger.git
cd ledger
~~~

### Usage
~~~bash
python3 demo.py   # transfers, a retry, an overdraft, and reconcile
~~~

Example output from a real run:

~~~text
fund alice 1000   -> applied
alice->bob 300    -> applied
retry same key    -> replayed (no double charge)
alice->bob 5000   -> rejected, overdraft
same key, new amt -> rejected: idempotency key reused with different request
balances          -> {'bank': -1000, 'alice': 700, 'bob': 300}
reconcile ok      -> True
~~~

Run the tests:

~~~bash
python3 -m unittest -q
~~~

## Project Structure
~~~text
ledger/
  ledger.py                   # ledger, transfer, reconcile
  demo.py                     # runnable walkthrough
  test_ledger.py              # tests including a 5-thread race
~~~

Images in `docs/images/` are rendered from real output; the HTML sources are in `docs/images/src/`.

## How It Works
`transfer()` opens a `BEGIN IMMEDIATE` transaction, so only one writer checks and updates balances at a time. It looks up the idempotency key first, then checks the source balance, then inserts the transfer and its two entries and commits. Any exception rolls back.

## Limitations
Single-node SQLite only; it does not model distributed transactions.

## Future Improvements
- Add holds and settlement as separate states.
- Expose the ledger over a small HTTP API.
- Store amounts with a currency code.

## Author
**Alaap Joshi** - Computer Science + Data Science, Rutgers University-New Brunswick
[GitHub](https://github.com/alaapjoshi) | [LinkedIn](https://linkedin.com/in/alaapjoshi)

## License
MIT. See [LICENSE](LICENSE).
