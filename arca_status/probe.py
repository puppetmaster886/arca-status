"""Probe ARCA/AFIP web-service status **without any credentials**.

WSFEv1 exposes an ``FEDummy`` method that returns the health of its three
back-end servers (AppServer / DbServer / AuthServer) with no login ticket and
no certificate — the ideal unauthenticated health check. WSAA has no such
method, so it gets a plain TLS/HTTP reachability probe of its WSDL.
"""
from __future__ import annotations

import time
from dataclasses import asdict, dataclass

from .transport import get_zeep_client, legacy_session

WSFE_WSDL = {
    "produccion": "https://servicios1.afip.gov.ar/wsfev1/service.asmx?wsdl",
    "homologacion": "https://wswhomo.afip.gov.ar/wsfev1/service.asmx?wsdl",
}
WSAA_WSDL = {
    "produccion": "https://wsaa.afip.gov.ar/ws/services/LoginCms?wsdl",
    "homologacion": "https://wsaahomo.afip.gov.ar/ws/services/LoginCms?wsdl",
}

_ENV_ALIASES = {
    "produccion": "produccion", "prod": "produccion", "production": "produccion",
    "homologacion": "homologacion", "homo": "homologacion",
    "homologación": "homologacion", "testing": "homologacion", "test": "homologacion",
}


def normalize_env(env: str) -> str:
    key = (env or "").strip().lower()
    if key not in _ENV_ALIASES:
        raise ValueError(
            f"env inválido {env!r}: usá 'produccion' u 'homologacion'"
        )
    return _ENV_ALIASES[key]


@dataclass
class WsfeStatus:
    """Result of an FEDummy probe against WSFEv1."""

    env: str
    reachable: bool
    app_server: str | None
    db_server: str | None
    auth_server: str | None
    latency_ms: int | None
    error: str | None = None

    @property
    def ok(self) -> bool:
        """True only when the service is reachable and all three servers are OK."""
        return self.reachable and all(
            (v or "").upper() == "OK"
            for v in (self.app_server, self.db_server, self.auth_server)
        )

    def to_dict(self) -> dict:
        data = asdict(self)
        data["service"] = "wsfev1"
        data["ok"] = self.ok
        return data


def probe_wsfe(env: str = "produccion", *, wsdl: str | None = None) -> WsfeStatus:
    """Read WSFEv1 health via FEDummy (no credentials). Never raises."""
    env = normalize_env(env)
    url = wsdl or WSFE_WSDL[env]
    t0 = time.monotonic()
    try:
        result = get_zeep_client(url).service.FEDummy()
        latency = int((time.monotonic() - t0) * 1000)
        return WsfeStatus(
            env=env,
            reachable=True,
            app_server=getattr(result, "AppServer", None),
            db_server=getattr(result, "DbServer", None),
            auth_server=getattr(result, "AuthServer", None),
            latency_ms=latency,
        )
    except Exception as exc:  # network / TLS / SOAP — degrade, never crash
        latency = int((time.monotonic() - t0) * 1000)
        return WsfeStatus(
            env=env, reachable=False, app_server=None, db_server=None,
            auth_server=None, latency_ms=latency,
            error=f"{type(exc).__name__}: {exc}",
        )


def probe_wsaa(env: str = "produccion", *, timeout: int = 15) -> dict:
    """TLS/HTTP reachability of WSAA (it has no unauthenticated dummy method)."""
    env = normalize_env(env)
    url = WSAA_WSDL[env]
    t0 = time.monotonic()
    try:
        resp = legacy_session().get(url, timeout=timeout)
        return {
            "service": "wsaa", "env": env,
            "reachable": resp.status_code < 500,
            "status_code": resp.status_code,
            "latency_ms": int((time.monotonic() - t0) * 1000),
        }
    except Exception as exc:
        return {
            "service": "wsaa", "env": env, "reachable": False, "status_code": None,
            "latency_ms": int((time.monotonic() - t0) * 1000),
            "error": f"{type(exc).__name__}: {exc}",
        }


def probe_all(env: str = "produccion") -> dict:
    """Both services at once: ``{"wsfev1": {...}, "wsaa": {...}}``."""
    return {"wsfev1": probe_wsfe(env).to_dict(), "wsaa": probe_wsaa(env)}
