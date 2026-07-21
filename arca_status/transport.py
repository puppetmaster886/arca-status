"""Shared zeep client construction for ARCA SOAP services (WSAA and WSFEv1).

Always obtain clients through get_zeep_client(): ARCA's servers use small DH
keys that Python 3.13's default OpenSSL config rejects, so the session lowers
SECLEVEL to 1 for these hosts only. Bypassing this produces opaque SSL
handshake errors. Clients are cached per WSDL because fetching and parsing the
WSDL takes seconds and ARCA's definitions don't change mid-process.
"""
import requests
import zeep
import zeep.transports
from requests.adapters import HTTPAdapter
from urllib3.util.ssl_ import create_urllib3_context

CONNECT_TIMEOUT = 30   # seconds for WSDL fetch / connection
OPERATION_TIMEOUT = 60  # seconds for each SOAP operation


class LegacySSLAdapter(HTTPAdapter):
    """Allow ARCA servers that use small DH keys (rejected by Python 3.13 defaults)."""

    def init_poolmanager(self, *args, **kwargs):
        ctx = create_urllib3_context()
        ctx.set_ciphers("DEFAULT@SECLEVEL=1")
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


def legacy_session() -> requests.Session:
    """A requests Session that tolerates ARCA's legacy TLS parameters."""
    session = requests.Session()
    session.mount("https://", LegacySSLAdapter())
    return session


_clients: dict[str, zeep.Client] = {}


def get_zeep_client(wsdl: str) -> zeep.Client:
    """Return a cached zeep client with legacy-SSL session and timeouts."""
    if wsdl not in _clients:
        transport = zeep.transports.Transport(
            session=legacy_session(),
            timeout=CONNECT_TIMEOUT,
            operation_timeout=OPERATION_TIMEOUT,
        )
        _clients[wsdl] = zeep.Client(wsdl=wsdl, transport=transport)
    return _clients[wsdl]
