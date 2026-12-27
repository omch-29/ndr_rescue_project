import os, sys, json
from pathlib import Path
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))
os.environ.update(DB_PATH=":memory:", ENABLE_EVAL_HOOKS="1", CONSOLE_TOKEN="t", LLM_API_KEY="")
import pytest
from fastapi.testclient import TestClient
from mock_tms.server import create_mock
from app.agent import Agent
from app.store import Store
from app import tms

EVENTS = [json.loads(l) for l in (ROOT / "data" / "ndr_events.jsonl").read_text().splitlines()]

def make(**flaky):
    mock = create_mock(**flaky)
    http = TestClient(mock, base_url="http://mock")
    def factory(key):
        c = tms.TMSClient(key, http=http, sleep=lambda s: None, max_attempts=12)
        c.limiter = tms.RateLimiter(limit=10**9)
        return c
    store = Store(":memory:")
    return Agent(store, factory), mock.state.mock

def event(reason, i=0):
    return [e for e in EVENTS if e["reason_code"] == reason][i]
