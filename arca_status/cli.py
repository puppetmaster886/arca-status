"""``arca-status`` — command-line check of ARCA/AFIP web-service health."""
from __future__ import annotations

import argparse
import json
import sys

from .probe import probe_wsaa, probe_wsfe


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="arca-status",
        description="Estado de los web services de ARCA/AFIP, sin credenciales.",
    )
    parser.add_argument(
        "--env", default="produccion",
        help="produccion (default) | homologacion",
    )
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    parser.add_argument(
        "--wsaa", action="store_true",
        help="incluir chequeo de alcance de WSAA",
    )
    args = parser.parse_args(argv)

    try:
        wsfe = probe_wsfe(args.env)
    except ValueError as exc:
        parser.error(str(exc))

    out: dict = {"wsfev1": wsfe.to_dict()}
    if args.wsaa:
        out["wsaa"] = probe_wsaa(args.env)

    if args.json:
        print(json.dumps(out, indent=2, ensure_ascii=False))
    else:
        state = "OK" if wsfe.ok else ("ALCANZABLE" if wsfe.reachable else "CAÍDO")
        print(
            f"WSFEv1 [{wsfe.env}]: {state}  "
            f"app={wsfe.app_server} db={wsfe.db_server} auth={wsfe.auth_server} "
            f"({wsfe.latency_ms} ms)"
        )
        if wsfe.error:
            print(f"  error: {wsfe.error}")
        if args.wsaa:
            w = out["wsaa"]
            reach = "ALCANZABLE" if w["reachable"] else "CAÍDO"
            print(f"WSAA   [{w['env']}]: {reach} (HTTP {w.get('status_code')}, {w['latency_ms']} ms)")

    return 0 if wsfe.ok else 1


if __name__ == "__main__":
    sys.exit(main())
