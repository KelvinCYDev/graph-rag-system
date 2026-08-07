# python -m pytest tests/test_api.py -v

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import httpx
import pytest


BASE_URL = "http://localhost:8001"


# =============================================================================
# Health Check
# =============================================================================

class TestHealth:
    def test_health(self):
        r = httpx.get(f"{BASE_URL}/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "ok"


# =============================================================================
# Document Upload
# =============================================================================

class TestUpload:
    def test_upload_txt(self):
        """Upload a real TXT file."""
        path = os.path.join(os.path.dirname(__file__), "..", "data", "mining_equipment.txt")
        with open(path, "rb") as f:
            r = httpx.post(
                f"{BASE_URL}/api/documents/upload",
                files={"file": ("surface_mining.txt", f)},
                timeout=1200
            )

        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "success"
        assert "doc_id" in data

    def test_upload_txt_unsupported(self):
        """Upload an unsupported file type."""
        r = httpx.post(
            f"{BASE_URL}/api/documents/upload",
            files={"file": ("test.xyz", b"hello")},
            timeout=10.0
        )
        assert r.status_code == 400

    def test_upload_no_file(self):
        """Upload without a file."""
        r = httpx.post(f"{BASE_URL}/api/documents/upload", timeout=10.0)
        assert r.status_code == 422

# =============================================================================
# Graph Data
# =============================================================================

class TestGraph:
    def test_graph(self):
        r = httpx.get(f"{BASE_URL}/api/documents/graph", timeout=10.0)
        assert r.status_code == 200
        data = r.json()
        assert "nodes" in data
        assert "relationships" in data


# =============================================================================
# Ask Question
# =============================================================================

class TestAsk:
    def test_ask(self):
        r = httpx.post(
            f"{BASE_URL}/api/queries/ask",
            params={"question": "What is surface mining?", "limit": 3},
            timeout=120.0
        )
        assert r.status_code == 200
        data = r.json()
        assert "answer" in data

    def test_ask_empty(self):
        r = httpx.post(
            f"{BASE_URL}/api/queries/ask",
            json={"question": ""},
            timeout=10.0
        )
        assert r.status_code == 400

# =============================================================================
# Clear Data (cleanup after tests)
# =============================================================================

# class TestClear:
#     def test_clear(self):
#         r = httpx.delete(f"{BASE_URL}/api/documents/clear", timeout=10.0)
#         assert r.status_code == 200
