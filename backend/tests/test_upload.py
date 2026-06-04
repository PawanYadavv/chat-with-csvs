"""
Integration test for POST /upload.

Uploads two CSVs (one containing a missing value) and checks that:
  * both tables come back,
  * row/column counts are right,
  * the schema reports the missing value,
  * a session_id is returned.
"""

import io

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SALES = b"date,region,revenue\n2024-01-15,North,1200\n2024-02-02,North,\n"
REGIONS = b"region,manager\nNorth,Alice\nSouth,Bob\n"


def test_upload_multiple_csvs():
    response = client.post(
        "/upload",
        files=[
            ("files", ("sales_2024.csv", io.BytesIO(SALES), "text/csv")),
            ("files", ("regions.csv", io.BytesIO(REGIONS), "text/csv")),
        ],
    )

    assert response.status_code == 200
    body = response.json()

    # session + two tables returned
    assert body["session_id"]
    assert len(body["tables"]) == 2

    # the top-level key is "schema" (aliased), not "schemas"
    assert "schema" in body

    # find the sales table summary
    sales = next(t for t in body["tables"] if t["table_id"] == "sales_2024")
    assert sales["row_count"] == 2
    assert sales["column_count"] == 3
    assert sales["columns"] == ["date", "region", "revenue"]

    # cleaning filled the one missing revenue value, so the schema now shows 0 nulls
    revenue_col = next(
        c for c in body["schema"]["sales_2024"]["columns"] if c["name"] == "revenue"
    )
    assert revenue_col["null_count"] == 0
    assert revenue_col["non_null_count"] == 2

    # the cleaning report should record that one missing value was filled
    assert sales["cleaning_report"]["missing_values_filled"] == 1


def test_upload_rejects_non_csv():
    response = client.post(
        "/upload",
        files=[("files", ("notes.txt", io.BytesIO(b"hello"), "text/plain"))],
    )
    assert response.status_code == 400
