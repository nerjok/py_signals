import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from signals_app.services import market
from signals_app.main import create_app

UPTREND = np.linspace(10, 50, 120)
DOWNTREND = np.concatenate([UPTREND, np.linspace(50, 10, 60)])


@pytest.fixture
def prices(monkeypatch):
    data = {"AAPL": UPTREND}

    def fake_get_closes(ticker, *, force=False):
        values = data.get(ticker.upper())
        if values is None:
            return pd.Series(dtype=float)
        return pd.Series(values, index=pd.bdate_range("2024-01-01", periods=len(values)), dtype=float)

    monkeypatch.setattr(market, "get_closes", fake_get_closes)
    return data


@pytest.fixture
def make_client(prices):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    app = create_app(sessionmaker(bind=engine, expire_on_commit=False), enable_monitor=False)
    clients = []

    def _make(username):
        c = TestClient(app)
        c.__enter__()
        clients.append(c)
        assert c.post("/api/register", json={"username": username, "password": "secret1"}).status_code == 201
        return c

    yield _make
    for c in clients:
        c.__exit__(None, None, None)


def test_requires_login(make_client):
    c = make_client("alice")
    c.post("/api/logout")
    assert c.get("/api/subscriptions").status_code == 401


def test_crossover_creates_signal_only_after_state_change(make_client, prices):
    c = make_client("alice")

    r = c.post("/api/subscriptions", json={"ticker": "aapl"})
    assert r.status_code == 201
    assert r.json()["ticker"] == "AAPL" and r.json()["state"] == "bullish"
    assert c.post("/api/subscriptions", json={"ticker": "AAPL"}).status_code == 409

    # No state change -> no signal (subscribing doesn't alert on historic crosses).
    assert c.post("/api/check").json() == []

    prices["AAPL"] = DOWNTREND
    created = c.post("/api/check").json()
    assert [s["direction"] for s in created] == ["bearish"]

    unseen = c.get("/api/signals?unseen=true").json()
    assert [s["id"] for s in unseen] == [created[0]["id"]]
    c.post("/api/signals/seen", json=[created[0]["id"]])
    assert c.get("/api/signals?unseen=true").json() == []
    assert len(c.get("/api/signals").json()) == 1


def test_unknown_ticker_rejected(make_client):
    c = make_client("alice")
    assert c.post("/api/subscriptions", json={"ticker": "NOPE"}).status_code == 400
    assert c.post("/api/subscriptions", json={"ticker": "bad ticker!"}).status_code == 400


def test_users_are_isolated(make_client, prices):
    alice, bob = make_client("alice"), make_client("bob")
    sub_id = alice.post("/api/subscriptions", json={"ticker": "AAPL"}).json()["id"]

    assert bob.get("/api/subscriptions").json() == []
    assert bob.delete(f"/api/subscriptions/{sub_id}").status_code == 404

    prices["AAPL"] = DOWNTREND
    assert len(alice.post("/api/check").json()) == 1
    assert bob.get("/api/signals").json() == []

    assert alice.delete(f"/api/subscriptions/{sub_id}").status_code == 204
    assert alice.get("/api/subscriptions").json() == []
