"""
Lambda handler — Users
Rutas:
  GET /users/{client_id}/profile
  GET /users/{client_id}/orders
"""

import json
import os
import boto3
import redis
from decimal import Decimal

# ── Config ────────────────────────────────────────────────
ENDPOINT_URL  = os.environ.get("DYNAMO_ENDPOINT", "http://localhost:4566")
TABLE_NAME    = os.environ.get("DYNAMO_TABLE", "MiMercadoGlobal")
REDIS_HOST    = os.environ.get("REDIS_HOST", "localhost")
REDIS_PORT    = int(os.environ.get("REDIS_PORT", 6379))
CACHE_TTL     = int(os.environ.get("CACHE_TTL", 60))

# ── Clientes (inicializados una sola vez en warm start) ───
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


def _ok(data, source: str, status: int = 200):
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


# ── Lógica de negocio ─────────────────────────────────────
def get_profile(client_id: str):
    key = f"profile:{client_id}"
    cached = _cache_get(key)
    if cached:
        return _ok(cached, "cache")

    response = table.get_item(
        Key={"PK": f"CLI#{client_id}", "SK": f"CLIPERFIL#{client_id}"}
    )
    item = response.get("Item")
    if not item:
        return _err("User not found")

    _cache_set(key, item)
    return _ok(item, "dynamodb")


def get_orders(client_id: str, limit: int = 5):
    from boto3.dynamodb.conditions import Key

    key = f"orders:{client_id}"
    cached = _cache_get(key)
    if cached:
        return _ok(cached, "cache")

    response = table.query(
        KeyConditionExpression=Key("PK").eq(f"CLI#{client_id}") & Key("SK").begins_with("CLIPED#"),
        ScanIndexForward=False,
        Limit=limit,
    )
    items = response.get("Items", [])
    _cache_set(key, items)
    return _ok(items, "dynamodb")


# ── Entry point ───────────────────────────────────────────
def handler(event, context):
    http   = event.get("requestContext", {}).get("http", {})
    method = http.get("method", event.get("httpMethod", "GET"))
    path   = http.get("path", event.get("path", "/"))
    params = event.get("pathParameters") or {}

    client_id = params.get("client_id", "1")

    if path.endswith("/profile"):
        return get_profile(client_id)
    elif path.endswith("/orders"):
        return get_orders(client_id)
    else:
        return _err("Route not found", 404)
