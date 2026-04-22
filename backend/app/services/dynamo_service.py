import boto3
from app.config import AWS_REGION, DYNAMO_ENDPOINT, DYNAMO_TABLE, AWS_ACCESS_KEY, AWS_SECRET_KEY
from decimal import Decimal

def get_table():
    dynamodb = boto3.resource(
        "dynamodb",
        region_name=AWS_REGION,
        endpoint_url=DYNAMO_ENDPOINT,
        aws_access_key_id=AWS_ACCESS_KEY,
        aws_secret_access_key=AWS_SECRET_KEY,
    )
    return dynamodb.Table(DYNAMO_TABLE)

def get_user_profile(client_id: str):
    table = get_table()
    response = table.get_item(
        Key={"PK": f"CLI#{client_id}", "SK": f"CLIPERFIL#{client_id}"}
    )
    return response.get("Item")

def get_last_orders(client_id: str, limit: int = 5):
    from boto3.dynamodb.conditions import Key
    table = get_table()
    response = table.query(
        KeyConditionExpression=Key("PK").eq(f"CLI#{client_id}") & Key("SK").begins_with("CLIPED#"),
        ScanIndexForward=False,
        Limit=limit
    )
    return response.get("Items", [])

def get_order_detail(order_id: str):
    from boto3.dynamodb.conditions import Key
    table = get_table()
    response = table.query(
        KeyConditionExpression=Key("PK").eq("CLI#1") & Key("SK").eq(f"CLIPED#{order_id}")
    )
    items = response.get("Items", [])
    return items[0] if items else None

def get_order_items(order_id: str):
    from boto3.dynamodb.conditions import Key
    table = get_table()
    response = table.query(
        KeyConditionExpression=Key("PK").eq(f"PED#{order_id}") & Key("SK").begins_with("PED-ITEM#")
    )
    return response.get("Items", [])

def create_order(client_id: str, order_id: str, order_data: dict):
    table = get_table()

    table.put_item(Item={
        "PK": f"CLI#{client_id}",
        "SK": f"CLIPED#{order_id}",
        "nombreCliente": order_data["nombreCliente"],
        "estadoPedido": "Pendiente",
        "fechaPedido": order_data["fechaPedido"],
        "direccionEnvio": order_data["direccionEnvio"],
        "total": Decimal(str(order_data["total"]))
    })

    for item in order_data["items"]:
        table.put_item(Item={
            "PK": f"PED#{order_id}",
            "SK": f"PED-ITEM#{item['itemId']}",
            "cantidadItem": Decimal(str(item["cantidadItem"])),
            "precioItem": Decimal(str(item["precioItem"])),
            "subtotal": Decimal(str(item["subtotal"]))
        })