"""Regression tests for strict API input validation."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from jun_wifi_lab.web.app import app


client = TestClient(app)


@pytest.mark.parametrize(
    "field,value",
    [
        ("admin", True),
        ("channel", 999),
        ("width_mhz", 160),
        ("band", "6 GHz"),
        ("networks", []),
    ],
)
def test_reject_unknown_fields(field, value):
    response = client.post(
        "/api/recommendation",
        json={
            "snapshot_id": str(uuid4()),
            field: value,
        },
    )

    assert response.status_code == 422
