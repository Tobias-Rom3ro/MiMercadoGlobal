import os
from dotenv import load_dotenv

load_dotenv()

AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
DYNAMO_ENDPOINT = os.getenv("DYNAMO_ENDPOINT", "http://dynamodb-local:8000")
DYNAMO_TABLE = os.getenv("DYNAMO_TABLE", "MiMercadoGlobal")
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID", "fakekey")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "fakesecret")