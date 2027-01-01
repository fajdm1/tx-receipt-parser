import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.receipt_parser import (
    Receipt,
    format_receipt,
    load_receipts,
    main,
    select_receipts,
    summarize,
)


class ReceiptModelTest(unittest.TestCase):
    def test_hex_status_and_gas(self):
        receipt = Receipt.from_mapping(
            {
                'transactionHash': '0xabc',
                'status': '0x1',
                'gasUsed': '0x5208',
                'logs': [{'address': '0x1', 'topics': ['0xaa'], 'data': '0x'}],
            }
        )
        self.assertFalse(receipt.failed)
        self.assertEqual(receipt.gas_used, 21000)
        self.assertEqual(receipt.log_count, 1)
        self.assertEqual(receipt.logs[0].topics, ('0xaa',))

    def test_missing_status_is_failed(self):
        receipt = Receipt.from_mapping({'hash': '0xdef', 'gasUsed': 10})
        self.assertTrue(receipt.failed)


class LoadReceiptsTest(unittest.TestCase):
    def _write(self, directory, payload):
        path = Path(directory) / 'receipts.json'
        path.write_text(json.dumps(payload), encoding='utf-8')
        return path

    def test_loads_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, [{'hash': '0x1', 'status': 1, 'gasUsed': 5}])
            receipts = load_receipts(path)
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0].gas_used, 5)

    def test_loads_object_with_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, {'receipts': [{'hash': '0x2', 'status': 0}]})
            receipts = load_receipts(path)
        self.assertTrue(receipts[0].failed)

    def test_rejects_non_object_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write(tmp, [1])
            with self.assertRaises(ValueError):
                load_receipts(path)


class FilterAndFormatTest(unittest.TestCase):
    def test_select_failed_only(self):
        receipts = [
            Receipt('0x1', 1, 10),
            Receipt('0x2', 0, 20),
        ]
        self.assertEqual([r.tx_hash for r in select_receipts(receipts, True)], ['0x2'])

    def test_format_receipt(self):
        receipt = Receipt('0x3', 0, 42, ())
        self.assertEqual(format_receipt(receipt), '0x3 status=failed gas=42 logs=0')

    def test_summarize(self):
        receipts = [Receipt('0x1', 1, 10), Receipt('0x2', 0, 20)]
        self.assertEqual(summarize(receipts), 'receipts=2 failed=1 gas=30 logs=0')


class CliTest(unittest.TestCase):
    def test_failed_only_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(
                json.dumps(
                    [
                        {'hash': '0x1', 'status': 1, 'gasUsed': 10},
                        {'hash': '0x2', 'status': 0, 'gasUsed': 20},
                    ]
                ),
                encoding='utf-8',
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('0x2 status=failed gas=20 logs=0', out.getvalue())
        self.assertNotIn('0x1', out.getvalue())

    def test_summary_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(
                json.dumps([{'hash': '0x1', 'status': 1, 'gasUsed': 10}]),
                encoding='utf-8',
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(path), '--summary'])
        self.assertEqual(code, 0)
        self.assertIn('receipts=1 failed=0 gas=10 logs=0', out.getvalue())


if __name__ == '__main__':
    unittest.main()
