from fastapi.testclient import TestClient

from jun_wifi_lab.web.app import app

client = TestClient(app)


def test_intelligence_page():
    response = client.get("/intelligence")

    assert response.status_code == 200
    assert "CHANNEL INTELLIGENCE" in response.text


def test_scan_button():
    response = client.get("/intelligence")

    assert 'id="scanButton"' in response.text


def test_ap_selection():
    response = client.get("/intelligence")

    assert 'id="apSelect"' in response.text


def test_analyze_button():
    response = client.get("/intelligence")

    assert 'id="analyzeButton"' in response.text


def test_recommendation_api_reference():
    response = client.get("/intelligence")

    assert "/api/recommendation" in response.text


def test_snapshot_expiration_reference():
    response = client.get("/intelligence")

    assert "Snapshot expired" in response.text


def test_dashboard_navigation():
    response = client.get("/dashboard")

    assert 'href="/intelligence"' in response.text


def test_scanner_navigation():
    response = client.get("/scanner")

    assert 'href="/intelligence"' in response.text


def test_model_limitations():
    response = client.get("/intelligence")

    assert "Model Limitations" in response.text
