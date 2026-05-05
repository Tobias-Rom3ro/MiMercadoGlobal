"""
destroy.py — Elimina todos los recursos de MiMercadoGlobal en MiniStack
"""

import boto3

ENDPOINT   = "http://localhost:4566"
REGION     = "us-east-1"
TABLE_NAME = "MiMercadoGlobal"

BOTO_KWARGS = dict(
    endpoint_url=ENDPOINT,
    region_name=REGION,
    aws_access_key_id="test",
    aws_secret_access_key="test",
)

dynamo = boto3.client("dynamodb",     **BOTO_KWARGS)
lam    = boto3.client("lambda",       **BOTO_KWARGS)
apigw  = boto3.client("apigatewayv2", **BOTO_KWARGS)


def _delete_table():
    try:
        dynamo.delete_table(TableName=TABLE_NAME)
        waiter = dynamo.get_waiter("table_not_exists")
        waiter.wait(TableName=TABLE_NAME)
        print(f"  ✔  Tabla '{TABLE_NAME}' eliminada")
    except dynamo.exceptions.ResourceNotFoundException:
        print(f"  ⚠  Tabla '{TABLE_NAME}' no existe — omitiendo")


def _delete_lambdas():
    for fn_name in ["mmg-users", "mmg-orders"]:
        try:
            lam.delete_function(FunctionName=fn_name)
            print(f"  ✔  Lambda '{fn_name}' eliminada")
        except lam.exceptions.ResourceNotFoundException:
            print(f"  ⚠  Lambda '{fn_name}' no existe — omitiendo")


def _delete_apis():
    resp = apigw.get_apis()
    for api in resp.get("Items", []):
        if api["Name"] == "MiMercadoGlobal-API":
            apigw.delete_api(ApiId=api["ApiId"])
            print(f"  ✔  API Gateway '{api['ApiId']}' eliminada")


def destroy_all():
    print("\n" + "═"*55)
    print("  MiMercadoGlobal — Destroy")
    print("═"*55)
    _delete_apis()
    _delete_lambdas()
    _delete_table()
    print("\n  ✅  Recursos eliminados\n")


if __name__ == "__main__":
    destroy_all()
