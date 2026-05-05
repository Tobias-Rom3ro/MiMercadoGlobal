"""
Lambda handler — Orders
Rutas:
  GET  /orders/{order_id}
  POST /orders/
"""

import json
import os
import uuid
import boto3
import redis
from decimal import Decimal
from datetime import date

# ── Config ────────────────────────────────────────────────
ENDPOINT_URL = os.environ.get("DYNAMO_ENDPOINT", "http://localhost:4566")
TABLE_NAME   = os.environ.get("DYNAMO_TABLE", "MiMercadoGlobal")
REDIS_HOST   = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT   = int(os.environ.get("REDIS_PORT", 6379))
CACHE_TTL    = int(os.environ.get("CACHE_TTL", 60))

dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url=ENDPOINT_URL,
    region_name=os.environ.get("AWS_DEFAULT_REGION", "us-east-1"),
    aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID", "test"),
    aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY", "test"),
)
table = dynamodb.Table(TABLE_NAME)

redis_client = redis.Redis(
    host=REDIS_HOST, port=REDIS_PORT, decode_responses=True
)


# ── Helpers ───────────────────────────────────────────────
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def _ok(data, source: str = "dynamodb", status: int = 200):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({"source": source, "data": data}, cls=DecimalEncoder),
    }


def _err(msg: str, status: int = 404):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps({"detail": msg}),
    }


def _cache_get(key: str):
    val = redis_client.get(key)
    return json.loads(val) if val else None


def _cache_set(key: str, data):
    redis_client.setex(key, CACHE_TTL, json.dumps(data, cls=DecimalEncoder))


def _cache_del(key: str):
    redis_client.delete(key)


# ── Lógica de negocio ─────────────────────────────────────
def get_order(order_id: str):
    from boto3.dynamodb.conditions import Key

    key = f"order:{order_id}"
    cached = _cache_get(key)
    if cached:
        return _ok(cached, "cache")

    # Buscar cabecera del pedido (hardcoded CLI#1 igual que el original)
    resp = table.query(
        KeyConditionExpression=Key("PK").eq("CLI#1") & Key("SK").eq(f"CLIPED#{order_id}")
    )
    items = resp.get("Items", [])
    if not items:
        return _err("Order not found")

    order = items[0]

    # Buscar ítems
    resp2 = table.query(
        KeyConditionExpression=Key("PK").eq(f"PED#{order_id}") & Key("SK").begins_with("PED-ITEM#")
    )
    order["items"] = resp2.get("Items", [])

    _cache_set(key, order)
    return _ok(order, "dynamodb")


def create_order(body: dict):
    client_id = body.get("clientId", "1")
    order_id  = str(uuid.uuid4())[:8].upper()

    table.put_item(Item={
        "PK": f"CLI#{client_id}",
        "SK": f"CLIPED#{order_id}",
        "nombreCliente": client_id,
        "estadoPedido":  "Pendiente",
        "fechaPedido":   body.get("fechaPedido", str(date.today())),
        "direccionEnvio": body.get("direccionEnvio", ""),
        "total": Decimal(str(body.get("total", 0))),
    })

    for item in body.get("items", []):
        table.put_item(Item={
            "PK": f"PED#{order_id}",
            "SK": f"PED-ITEM#{item['itemId']}",
            "cantidadItem": Decimal(str(item["cantidadItem"])),
            "precioItem":   Decimal(str(item["precioItem"])),
            "subtotal":     Decimal(str(item["subtotal"])),
        })

    # Invalidar caché de pedidos del cliente
    _cache_del(f"orders:{client_id}")

    return {
        "statusCode": 201,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps({"message": "Pedido creado", "orderId": order_id}),
    }


# ── Entry point ───────────────────────────────────────────
def handler(event, context):
    http   = event.get("requestContext", {}).get("http", {})
    method = http.get("method", event.get("httpMethod", "GET"))
    path   = http.get("path", event.get("path", "/"))
    params = event.get("pathParameters") or {}

    if method == "GET":
        order_id = params.get("order_id", "555")
        return get_order(order_id)

    elif method == "POST":
        raw  = event.get("body", "{}")
        body = json.loads(raw) if isinstance(raw, str) else raw
        return create_order(body)

    return _err("Method not allowed", 405)
