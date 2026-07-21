"""Probe behaviour with a mocked zeep client — no network."""
import pytest

from arca_status import normalize_env, probe_wsfe
from arca_status import probe as probe_mod


class _Svc:
    def __init__(self, dummy):
        self._dummy = dummy

    def FEDummy(self):
        return self._dummy


class _Client:
    def __init__(self, dummy):
        self.service = _Svc(dummy)


class _Dummy:
    def __init__(self, app="OK", db="OK", auth="OK"):
        self.AppServer = app
        self.DbServer = db
        self.AuthServer = auth


def _patch(monkeypatch, *, dummy=None, exc=None):
    def fake_client(_url):
        if exc is not None:
            raise exc
        return _Client(dummy if dummy is not None else _Dummy())

    monkeypatch.setattr(probe_mod, "get_zeep_client", fake_client)


def test_all_servers_ok(monkeypatch):
    _patch(monkeypatch, dummy=_Dummy())
    s = probe_wsfe("prod")
    assert s.env == "produccion"
    assert s.reachable and s.ok
    d = s.to_dict()
    assert d["ok"] is True
    assert d["service"] == "wsfev1"
    assert d["app_server"] == "OK"


def test_degraded_server_is_reachable_but_not_ok(monkeypatch):
    _patch(monkeypatch, dummy=_Dummy(db="ERROR"))
    s = probe_wsfe("homologacion")
    assert s.reachable
    assert not s.ok


def test_network_failure_is_unreachable(monkeypatch):
    _patch(monkeypatch, exc=ConnectionError("boom"))
    s = probe_wsfe("produccion")
    assert not s.reachable
    assert not s.ok
    assert "ConnectionError" in (s.error or "")
    assert s.latency_ms is not None


def test_env_normalization():
    assert normalize_env("PROD") == "produccion"
    assert normalize_env(" Homologación ") == "homologacion"
    assert normalize_env("homo") == "homologacion"
    with pytest.raises(ValueError):
        normalize_env("mars")
