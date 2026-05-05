"""
deploy.py — IaC con boto3 para MiMercadoGlobal sobre MiniStack
==============================================================
Aprovisiona:
  1. DynamoDB  — tabla MiMercadoGlobal (Single Table Design)
  2. ElastiCache/Redis — a través de MiniStack (Redis real)
  3. Lambda    — funciones users y orders (ZIP con dependencias)
  4. API Gateway v2 (HTTP API) — rutas y stage

Uso:
  python deploy.py            # desplegar todo
  python deploy.py --seed     # desplegar + insertar datos de prueba
  python deploy.py --seed --destroy-first  # limpiar y redesplegar
"""

import argparse
import boto3
import io
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from decimal import Decimal
import tempfile, shutil

# ─── Configuración ────────────────────────────────────────────────────────────
# ─── Configuración ────────────────────────────────────────────────────────────
ENDPOINT        = os.environ.get("MINISTACK_ENDPOINT", "http://localhost:4566")
REGION          = "us-east-1"
ACCOUNT_ID      = "000000000000"
TABLE_NAME      = "MiMercadoGlobal"
REDIS_HOST      = "localhost"
REDIS_PORT      = 6379
LAMBDA_ROLE_ARN = f"arn:aws:iam::{ACCOUNT_ID}:role/lambda-role"
REDIS_HOST_LAMBDA = os.environ.get("REDIS_HOST_LAMBDA", "redis")

COMMON_ENV = {
    "Variables": {
        "DYNAMO_ENDPOINT":       ENDPOINT,
        "DYNAMO_TABLE":          TABLE_NAME,
        "AWS_DEFAULT_REGION":    REGION,
        "AWS_ACCESS_KEY_ID":     "test",
        "AWS_SECRET_ACCESS_KEY": "test",
        "REDIS_HOST":            REDIS_HOST_LAMBDA,
        "REDIS_PORT":            str(REDIS_PORT),
        "CACHE_TTL":             "60",
    }
}

LAMBDAS_DIR = Path(__file__).parent / "lambdas"
REQS_FILE   = Path(__file__).parent / "requirements-lambda.txt"
_SHARED_PKG_DIR: Path | None = None

# ─── Clientes boto3 ───────────────────────────────────────────────────────────
BOTO_KWARGS = dict(
    endpoint_url=ENDPOINT,
    region_name=REGION,
    aws_access_key_id="test",
    aws_secret_access_key="test",
)

dynamo   = boto3.client("dynamodb",       **BOTO_KWARGS)
lam      = boto3.client("lambda",         **BOTO_KWARGS)
apigw    = boto3.client("apigatewayv2",   **BOTO_KWARGS)
iam      = boto3.client("iam",            **BOTO_KWARGS)


# ─── Utilidades ───────────────────────────────────────────────────────────────
def log(msg: str):
    print(f"  ✔  {msg}")

def warn(msg: str):
    print(f"  ⚠  {msg}")

def step(msg: str):
    print(f"\n{'─'*55}")
    print(f"  {msg}")
    print(f"{'─'*55}")


# ─── 1. IAM Role (stub para MiniStack) ───────────────────────────────────────
def ensure_iam_role():
    step("IAM — Creando rol de ejecución Lambda (stub)")
    trust = json.dumps({
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole",
        }],
    })
    try:
        iam.create_role(
            RoleName="lambda-role",
            AssumeRolePolicyDocument=trust,
        )
        log("Rol 'lambda-role' creado")
    except iam.exceptions.EntityAlreadyExistsException:
        log("Rol 'lambda-role' ya existe — omitiendo")


# ─── 2. DynamoDB ─────────────────────────────────────────────────────────────
def create_dynamo_table():
    step(f"DynamoDB — Tabla '{TABLE_NAME}'")
    try:
        dynamo.create_table(
            TableName=TABLE_NAME,
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        # Esperar a que la tabla esté ACTIVE
        waiter = dynamo.get_waiter("table_exists")
        waiter.wait(TableName=TABLE_NAME)
        log(f"Tabla '{TABLE_NAME}' creada y activa")
    except dynamo.exceptions.ResourceInUseException:
        log(f"Tabla '{TABLE_NAME}' ya existe — omitiendo")


# ─── 3. Empaquetar Lambda ─────────────────────────────────────────────────────
def _install_deps_shared() -> Path:
    """Instala dependencias una sola vez y reutiliza para todas las Lambdas."""
    global _SHARED_PKG_DIR
    if _SHARED_PKG_DIR and _SHARED_PKG_DIR.exists():
        log("Dependencias ya instaladas — reutilizando cache")
        return _SHARED_PKG_DIR

    tmp_root = Path(tempfile.gettempdir()) / "iac_build" / "shared_pkg"
    if tmp_root.exists():
        shutil.rmtree(tmp_root)
    tmp_root.mkdir(parents=True)

    print("     Instalando dependencias compartidas (una sola vez)...")
    subprocess.run(
        [
            sys.executable, "-m", "pip", "install",
            "-r", str(REQS_FILE),
            "--target", str(tmp_root),
            "--quiet",
        ],
        check=True,
    )
    _SHARED_PKG_DIR = tmp_root
    log("Dependencias instaladas")
    return tmp_root


def _build_zip(handler_dir: Path, pkg_dir: Path) -> bytes:
    """Crea un ZIP con handler.py + dependencias."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # Handler
        handler_path = handler_dir / "handler.py"
        zf.write(handler_path, "handler.py")

        # Dependencias
        for file in pkg_dir.rglob("*"):
            if file.is_file():
                arcname = str(file.relative_to(pkg_dir))
                zf.write(file, arcname)

    return buf.getvalue()


def _get_zip(lambda_name: str) -> bytes:
    pkg_dir     = _install_deps_shared()
    handler_dir = LAMBDAS_DIR / lambda_name
    zip_bytes   = _build_zip(handler_dir, pkg_dir)
    log(f"ZIP '{lambda_name}' listo ({len(zip_bytes) // 1024} KB)")
    return zip_bytes


# ─── 4. Lambda functions ─────────────────────────────────────────────────────
LAMBDA_DEFS = {
    "mmg-users": {
        "dir":     "users",
        "handler": "handler.handler",
        "desc":    "MiMercadoGlobal — Usuarios",
    },
    "mmg-orders": {
        "dir":     "orders",
        "handler": "handler.handler",
        "desc":    "MiMercadoGlobal — Pedidos",
    },
}


def deploy_lambda(fn_name: str, cfg: dict) -> str:
    """Crea o actualiza una función Lambda. Devuelve el ARN."""
    zip_bytes = _get_zip(cfg["dir"])
    code      = {"ZipFile": zip_bytes}

    try:
        resp = lam.create_function(
            FunctionName=fn_name,
            Runtime="python3.11",
            Role=LAMBDA_ROLE_ARN,
            Handler=cfg["handler"],
            Code=code,
            Description=cfg["desc"],
            Timeout=30,
            MemorySize=256,
            Environment=COMMON_ENV,
        )
        arn = resp["FunctionArn"]
        log(f"Lambda '{fn_name}' creada → {arn}")
    except lam.exceptions.ResourceConflictException:
        # Actualizar código y configuración
        lam.update_function_code(FunctionName=fn_name, ZipFile=zip_bytes)
        resp = lam.update_function_configuration(
            FunctionName=fn_name,
            Handler=cfg["handler"],
            Environment=COMMON_ENV,
            Timeout=30,
            MemorySize=256,
        )
        arn = resp["FunctionArn"]
        log(f"Lambda '{fn_name}' actualizada → {arn}")

    # Esperar a que la función esté activa
    waiter = lam.get_waiter("function_active")
    waiter.wait(FunctionName=fn_name)
    return arn


def deploy_lambdas() -> dict:
    step("Lambda — Empaquetando y desplegando funciones")
    arns = {}
    for fn_name, cfg in LAMBDA_DEFS.items():
        arns[fn_name] = deploy_lambda(fn_name, cfg)
    return arns


# ─── 5. API Gateway v2 ───────────────────────────────────────────────────────
def _add_lambda_permission(fn_name: str, api_id: str):
    """Permite que API Gateway invoque la Lambda."""
    stmt_id = f"apigw-{api_id}"
    try:
        lam.add_permission(
            FunctionName=fn_name,
            StatementId=stmt_id,
            Action="lambda:InvokeFunction",
            Principal="apigateway.amazonaws.com",
            SourceArn=f"arn:aws:execute-api:{REGION}:{ACCOUNT_ID}:{api_id}/*",
        )
    except lam.exceptions.ResourceConflictException:
        pass  # permiso ya existe


def create_api_gateway(lambda_arns: dict) -> str:
    step("API Gateway v2 — Creando HTTP API")

    # Crear la API
    api = apigw.create_api(
        Name="MiMercadoGlobal-API",
        ProtocolType="HTTP",
        CorsConfiguration={
            "AllowOrigins": ["*"],
            "AllowMethods": ["GET", "POST", "OPTIONS"],
            "AllowHeaders": ["Content-Type"],
        },
    )
    api_id = api["ApiId"]
    log(f"API creada: {api_id}")

    # Integración users
    users_arn = lambda_arns["mmg-users"]
    int_users = apigw.create_integration(
        ApiId=api_id,
        IntegrationType="AWS_PROXY",
        IntegrationUri=users_arn,
        PayloadFormatVersion="2.0",
    )
    # Integración orders
    orders_arn = lambda_arns["mmg-orders"]
    int_orders = apigw.create_integration(
        ApiId=api_id,
        IntegrationType="AWS_PROXY",
        IntegrationUri=orders_arn,
        PayloadFormatVersion="2.0",
    )

    users_int_id  = int_users["IntegrationId"]
    orders_int_id = int_orders["IntegrationId"]

    # Rutas
    routes = [
        ("GET /users/{client_id}/profile", users_int_id),
        ("GET /users/{client_id}/orders",  users_int_id),
        ("GET /orders/{order_id}",         orders_int_id),
        ("POST /orders",                   orders_int_id),
    ]
    for route_key, int_id in routes:
        apigw.create_route(
            ApiId=api_id,
            RouteKey=route_key,
            Target=f"integrations/{int_id}",
        )
        log(f"Ruta: {route_key}")

    # Stage de despliegue
    apigw.create_stage(
        ApiId=api_id,
        StageName="$default",
        AutoDeploy=True,
    )

    # Permisos
    _add_lambda_permission("mmg-users",  api_id)
    _add_lambda_permission("mmg-orders", api_id)

    base_url = f"{ENDPOINT}/{api_id}"
    log(f"API URL base → {base_url}")
    (Path(__file__).parent / ".api_id").write_text(api_id)
    log(f"API ID guardado en .api_id")
    return base_url


# ─── 6. Seed data ────────────────────────────────────────────────────────────
def seed_data():
    step("Seed — Insertando datos de prueba en DynamoDB")
    ddb_res = boto3.resource("dynamodb", **BOTO_KWARGS)
    t = ddb_res.Table(TABLE_NAME)

    items = [
        # Perfil
        {
            "PK": "CLI#1", "SK": "CLIPERFIL#1",
            "nombreCliente": "Luis",
            "correo": "luis@email.com",
            "direccion": "Calle 10 #44-15",
        },
        # Pedido
        {
            "PK": "CLI#1", "SK": "CLIPED#555",
            "nombreCliente": "Luis",
            "estadoPedido": "Pagado",
            "fechaPedido": "2025-12-09",
            "direccionEnvio": "Calle 10 #44-15",
            "total": Decimal("1250"),
        },
        # Ítem 1
        {
            "PK": "PED#555", "SK": "PED-ITEM#1",
            "cantidadItem": Decimal("1"),
            "precioItem":   Decimal("1200"),
            "subtotal":     Decimal("1200"),
        },
        # Ítem 2
        {
            "PK": "PED#555", "SK": "PED-ITEM#2",
            "cantidadItem": Decimal("2"),
            "precioItem":   Decimal("25"),
            "subtotal":     Decimal("50"),
        },
    ]

    with t.batch_writer() as batch:
        for item in items:
            batch.put_item(Item=item)

    log(f"{len(items)} ítems insertados en '{TABLE_NAME}'")


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="IaC deploy para MiMercadoGlobal")
    parser.add_argument("--seed",          action="store_true", help="Insertar datos de prueba")
    parser.add_argument("--destroy-first", action="store_true", help="Eliminar recursos antes de crear")
    args = parser.parse_args()

    if args.destroy_first:
        from destroy import destroy_all
        destroy_all()
        time.sleep(2)

    print("\n" + "═"*55)
    print("  MiMercadoGlobal — IaC Deploy → MiniStack")
    print("═"*55)

    ensure_iam_role()
    create_dynamo_table()
    lambda_arns = deploy_lambdas()
    base_url    = create_api_gateway(lambda_arns)

    if args.seed:
        seed_data()

    print("\n" + "═"*55)
    print("  ✅  Despliegue completado")
    print("═"*55)
    print(f"""
  Endpoints disponibles:
  ┌─────────────────────────────────────────────────────────────┐
  │  GET  {base_url}/users/{{client_id}}/profile
  │  GET  {base_url}/users/{{client_id}}/orders
  │  GET  {base_url}/orders/{{order_id}}
  │  POST {base_url}/orders
  └─────────────────────────────────────────────────────────────┘

  Verifica con:
    curl {base_url}/users/1/profile
    curl {base_url}/users/1/orders
    curl {base_url}/orders/555
""")


if __name__ == "__main__":
    main()
