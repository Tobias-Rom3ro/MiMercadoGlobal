#!/usr/bin/env python3
"""
verify.py — Prueba rápida de todos los endpoints desplegados.
Obtiene el API ID desde MiniStack y ejecuta las llamadas.

Uso:
  python verify.py
  python verify.py --api-url http://localhost:4566/<api-id>
"""

import argparse
import json
import urllib.request
import urllib.error
from pathlib import Path

ENDPOINT = "http://localhost:4566"


def get_api_url() -> str:
    # Primero intenta leer el archivo generado por deploy.py
    api_id_file = Path(__file__).parent / ".api_id"
    if api_id_file.exists():
        api_id = api_id_file.read_text().strip()
        return f"{ENDPOINT}/{api_id}"
    
    # Fallback: consultar API Gateway
    import boto3
    apigw = boto3.client("apigatewayv2", endpoint_url=ENDPOINT,
                         region_name="us-east-1",
                         aws_access_key_id="test",
                         aws_secret_access_key="test")
    for api in apigw.get_apis().get("Items", []):
        if api["Name"] == "MiMercadoGlobal-API":
            return f"{ENDPOINT}/{api['ApiId']}"
    raise RuntimeError("API no encontrada. ¿Ya corriste deploy.py?")

def fetch(url: str, method: str = "GET", body: dict = None, api_id: str = ""):
    data = json.dumps(body).encode() if body else None
    req  = urllib.request.Request(url, data=data, method=method)
    if body:
        req.add_header("Content-Type", "application/json")
    if api_id:
        req.add_header("Host", f"{api_id}.execute-api.localhost")
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, json.loads(raw) if raw else {"detail": f"HTTP {e.code}"}
    except Exception as e:
        return 0, {"error": str(e)}

def run(base_url: str):
    # Extraer api_id de la URL o del host
    api_id = base_url.rstrip("/").split("/")[-1] if "/" in base_url else ""
    base   = f"{ENDPOINT}"  # siempre http://localhost:4566

    tests = [
        ("GET",  f"{base}/users/1/profile",  None,  "Perfil usuario 1"),
        ("GET",  f"{base}/users/1/orders",   None,  "Pedidos usuario 1"),
        ("GET",  f"{base}/orders/555",        None,  "Detalle pedido 555"),
        ("POST", f"{base}/orders",
            {
                "clientId": "1",
                "fechaPedido": "2026-01-15",
                "direccionEnvio": "Cra 5 #12-34",
                "total": 300,
                "items": [{"itemId": "A1", "cantidadItem": 2, "precioItem": 150, "subtotal": 300}],
            },
            "Crear nuevo pedido",
        ),
    ]

    print(f"\n  API ID: {api_id}")
    print(f"  Host header: {api_id}.execute-api.localhost\n")
    print(f"  {'TEST':<30} {'STATUS':>6}  RESULTADO")
    print("  " + "─" * 60)

    for method, url, body, desc in tests:
        status, resp = fetch(url, method, body, api_id)
        src  = resp.get("source", resp.get("error", resp.get("detail", "—"))) if isinstance(resp, dict) else "—"
        ok   = "✅" if 200 <= status < 300 else "❌"
        print(f"  {ok} {desc:<28} {status:>6}  {src}")

    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--api-url", help="URL base del API (sin trailing slash)")
    args = parser.parse_args()

    base_url = args.api_url or get_api_url()
    run(base_url)
