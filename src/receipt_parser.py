from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence


@dataclass(frozen=True)
class LogEntry:
    address: str
    topics: tuple[str, ...]
    data: str

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> 'LogEntry':
        address = str(raw.get('address', ''))
        topics_raw = raw.get('topics', [])
        if isinstance(topics_raw, list):
            topics = tuple(str(topic) for topic in topics_raw)
        else:
            topics = ()
        data = str(raw.get('data', ''))
        return cls(address=address, topics=topics, data=data)


@dataclass(frozen=True)
class Receipt:
    tx_hash: str
    status: int
    gas_used: int
    logs: tuple[LogEntry, ...] = field(default_factory=tuple)

    @property
    def failed(self) -> bool:
        return self.status != 1

    @property
    def log_count(self) -> int:
        return len(self.logs)

    @classmethod
    def from_mapping(cls, raw: dict[str, Any]) -> 'Receipt':
        tx_hash = str(
            raw.get('transactionHash')
            or raw.get('txHash')
            or raw.get('hash')
            or ''
        )
        status = _to_int(raw.get('status'), default=0)
        gas_used = _to_int(raw.get('gasUsed'), default=0)
        logs_raw = raw.get('logs', [])
        if isinstance(logs_raw, list):
            logs = tuple(
                LogEntry.from_mapping(item)
                for item in logs_raw
                if isinstance(item, dict)
            )
        else:
            logs = ()
        return cls(tx_hash=tx_hash, status=status, gas_used=gas_used, logs=logs)


def _to_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 0)
        except ValueError:
            return default
    return default


def load_receipts(path: Path) -> list[Receipt]:
    with path.open('r', encoding='utf-8') as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        rows = payload.get('receipts', [])
    elif isinstance(payload, list):
        rows = payload
    else:
        raise ValueError('receipt file must contain a list or an object with a receipts list')
    if not isinstance(rows, list):
        raise ValueError('receipts must be a list')
    receipts: list[Receipt] = []
    for index, raw in enumerate(rows):
        if not isinstance(raw, dict):
            raise ValueError(f'receipt at index {index} is not an object')
        receipts.append(Receipt.from_mapping(raw))
    return receipts


def select_receipts(receipts: Iterable[Receipt], failed_only: bool = False) -> list[Receipt]:
    if failed_only:
        return [receipt for receipt in receipts if receipt.failed]
    return list(receipts)


def format_receipt(receipt: Receipt) -> str:
    status = 'failed' if receipt.failed else 'ok'
    tx_hash = receipt.tx_hash or 'unknown'
    return f'{tx_hash} status={status} gas={receipt.gas_used} logs={receipt.log_count}'


def summarize(receipts: Iterable[Receipt]) -> str:
    rows = list(receipts)
    total_gas = sum(receipt.gas_used for receipt in rows)
    total_logs = sum(receipt.log_count for receipt in rows)
    failed = sum(1 for receipt in rows if receipt.failed)
    return f'receipts={len(rows)} failed={failed} gas={total_gas} logs={total_logs}'


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Inspect transaction receipts from JSON',
    )
    parser.add_argument('receipts', type=Path, help='JSON file with receipt rows')
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='print only receipts whose status is not 1',
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='print one aggregate line after receipt lines',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        receipts = load_receipts(args.receipts)
    except (OSError, ValueError) as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 2
    selected = select_receipts(receipts, failed_only=args.failed_only)
    for receipt in selected:
        print(format_receipt(receipt))
    if args.summary:
        print(summarize(selected))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
