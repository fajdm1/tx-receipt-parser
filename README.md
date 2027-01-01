# tx-receipt-parser

Parse transaction receipt JSON without a node connection.

```sh
python src/receipt_parser.py receipts.json --failed-only --summary
```

```text
0x9f status=failed gas=51250 logs=0
receipts=1 failed=1 gas=51250 logs=0
```

## How it works

`src/receipt_parser.py` loads a JSON array, or an object with a `receipts` array. Each row becomes a frozen `Receipt` dataclass. `status` and `gasUsed` accept decimal or `0x` hex strings. Logs are normalized into `LogEntry` records.

A receipt is treated as failed when `status` is anything other than `1`. Missing status is failed.

## Options

| Flag | Behavior |
| --- | --- |
| `--failed-only` | Print only failed receipts. |
| `--summary` | Append one aggregate line for the selected rows. |

Input shape:

```json
{
  "receipts": [
    {"transactionHash": "0x9f", "status": "0x0", "gasUsed": "0xc832", "logs": []}
  ]
}
```

Output is one line per selected receipt, then the optional summary line.

## Output format

```text
<tx-hash> status=<ok|failed> gas=<integer> logs=<integer>
receipts=<n> failed=<n> gas=<total> logs=<total>
```

Unknown transaction hashes print as `unknown`. A missing or unreadable file exits with code `2`.

## Project layout

```text
src/receipt_parser.py   dataclasses, JSON loader, formatter, CLI
tests/                  unittest coverage for parsing and filtering
```

## Development

```sh
python -m unittest discover -s tests -t .
python -m py_compile src/receipt_parser.py
```

Stdlib only. No RPC calls, no network access, no third-party packages.

## Limitations

Receipts must already be exported as JSON. The parser does not decode event topics or validate addresses. Hex quantities are converted with `int(value, 0)`; malformed values fall back to zero. See `LICENSE` for terms.
