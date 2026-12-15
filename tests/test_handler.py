import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))

from lambda_handler import lambda_handler, process_csv_text  # noqa: E402

CSV = """date,category,amount
2026-12-01,jardineria,120.50
2026-12-02,piscinas,85.00
2026-12-03,jardineria,60.00
2026-12-04,,40.00
2026-12-05,riego,no-es-numero
"""


class FakeS3:
    """Sustituto minimo de boto3 S3 para tests sin AWS."""

    def __init__(self, objects):
        self.objects = dict(objects)  # (bucket, key) -> bytes
        self.put_calls = []

    def get_object(self, Bucket, Key):
        return {"Body": io.BytesIO(self.objects[(Bucket, Key)])}

    def put_object(self, Bucket, Key, Body, ContentType=None):
        self.objects[(Bucket, Key)] = Body
        self.put_calls.append((Bucket, Key))


class TestProcessCsv(unittest.TestCase):
    def test_totals_and_dirty_rows(self):
        totals, valid, discarded = process_csv_text(CSV)
        self.assertEqual(totals, {"jardineria": 180.50, "piscinas": 85.00})
        self.assertEqual(valid, 3)
        self.assertEqual(discarded, 2)


class TestLambdaHandler(unittest.TestCase):
    def test_s3_event_writes_output_json(self):
        fake = FakeS3({("mi-bucket", "input/sales.csv"): CSV.encode("utf-8")})
        event = {
            "Records": [
                {
                    "s3": {
                        "bucket": {"name": "mi-bucket"},
                        "object": {"key": "input/sales.csv"},
                    }
                }
            ]
        }
        response = lambda_handler(event, s3_client=fake)
        self.assertEqual(response["processed"], 1)
        output = json.loads(fake.objects[("mi-bucket", "output/sales.json")])
        self.assertEqual(output["grand_total"], 265.50)
        self.assertEqual(output["rows_discarded"], 2)

    def test_ignores_objects_outside_input(self):
        fake = FakeS3({})
        event = {
            "Records": [
                {
                    "s3": {
                        "bucket": {"name": "mi-bucket"},
                        "object": {"key": "output/sales.json"},
                    }
                }
            ]
        }
        response = lambda_handler(event, s3_client=fake)
        self.assertEqual(response["processed"], 0)
        self.assertEqual(fake.put_calls, [])


if __name__ == "__main__":
    unittest.main()
