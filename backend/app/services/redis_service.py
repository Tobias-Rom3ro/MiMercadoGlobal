import json
import redis
import os
import logging
from decimal import Decimal

# Logger visible en docker logs backend
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("read_through")

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
CACHE_TTL = 60

client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)

def get_cached(key: str):
    val = client.get(key)
    if val:
        return json.loads(val)
    return None

def set_cached(key: str, data):
    client.setex(key, CACHE_TTL, json.dumps(data, cls=DecimalEncoder))

def delete_cached(key: str):
    client.delete(key)
    logger.info(f"  CACHE INVALIDADO | key='{key}'")

def read_through(key: str, fetch_fn):
    """Patrón Read-Through: busca en cache, si no existe llama fetch_fn y guarda resultado."""
    cached = get_cached(key)

    if cached is not None:
        logger.info(f" CACHE HIT     | key='{key}' → datos servidos desde Redis")
        return cached, "cache"

    logger.info(f" CACHE MISS    | key='{key}' → consultando DynamoDB...")
    data = fetch_fn()

    if data is not None:
        set_cached(key, data)
        logger.info(f" CACHE GUARDADO| key='{key}' → TTL={CACHE_TTL}s")

    return data, "dynamodb"