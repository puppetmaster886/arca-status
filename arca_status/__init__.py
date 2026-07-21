"""arca-status — check ARCA/AFIP web-service health without credentials.

>>> from arca_status import probe_wsfe
>>> s = probe_wsfe("produccion")
>>> s.ok, s.app_server, s.db_server, s.auth_server

Uses WSFEv1's unauthenticated ``FEDummy`` method. CLI: ``arca-status --json``.

Made by FactuARCA — https://factuarca.app
"""
from .probe import (
    WSAA_WSDL,
    WSFE_WSDL,
    WsfeStatus,
    normalize_env,
    probe_all,
    probe_wsaa,
    probe_wsfe,
)

__version__ = "0.1.0"

__all__ = [
    "probe_wsfe",
    "probe_wsaa",
    "probe_all",
    "WsfeStatus",
    "normalize_env",
    "WSFE_WSDL",
    "WSAA_WSDL",
    "__version__",
]
