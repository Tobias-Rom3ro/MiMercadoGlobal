# MiMercadoGlobal — IaC con MiniStack

Convierte el proyecto de Docker Compose + servicios locales a
**Infraestructura como Código** usando **boto3** sobre **MiniStack**
(alternativa gratuita y open-source a LocalStack).

## Arquitectura

```
Browser / curl
      │
      ▼
API Gateway v2 (MiniStack :4566)
      │
      ├── GET /users/{id}/profile  ──► Lambda mmg-users
      ├── GET /users/{id}/orders   ──► Lambda mmg-users
      ├── GET /orders/{id}         ──► Lambda mmg-orders
      └── POST /orders             ──► Lambda mmg-orders
                │                             │
                ▼                             ▼
           DynamoDB                        Redis
          (MiniStack)                  (contenedor real
                                        vía MiniStack)
```

## Estructura

```
iac/
├── deploy.py               ← Script IaC principal (boto3)
├── destroy.py              ← Teardown de todos los recursos
├── verify.py               ← Prueba de humo de los endpoints
├── docker-compose.yml      ← Stack completo con MiniStack
├── Dockerfile.deploy       ← Imagen del contenedor de deploy
├── requirements-lambda.txt ← Deps empaquetadas en el ZIP
└── lambdas/
    ├── users/
    │   └── handler.py      ← GET /users/{id}/profile y /orders
    └── orders/
        └── handler.py      ← GET y POST /orders
```

## Prerrequisitos

```bash
# Python 3.11+
python --version

# Docker
docker info

# Dependencias del script de deploy
pip install boto3 awscli redis
```

## Opción A — Ejecución local (recomendada para desarrollo)

### 1. Levantar MiniStack y Redis

```bash
# Crear red Docker compartida
docker network create mmg_net

# MiniStack (todos los servicios en :4566)
docker run -d \
  --name ministack \
  --network mmg_net \
  -p 4566:4566 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  -e DOCKER_NETWORK=mmg_net \
  ministackorg/ministack

# Redis
docker run -d \
  --name redis \
  --network mmg_net \
  -p 6379:6379 \
  redis:7-alpine

# Verificar MiniStack
curl http://localhost:4566/_ministack/health
```

### 2. Desplegar la infraestructura

```bash
cd iac/

# Desplegar + insertar datos de prueba
python deploy.py --seed

# Solo desplegar (sin datos)
python deploy.py

# Limpiar y redesplegar
python deploy.py --seed --destroy-first
```

### 3. Verificar endpoints

```bash
python verify.py
```

O con curl (copia el API ID que muestra deploy.py):

```bash
API_URL="http://localhost:4566/<api-id>"

curl $API_URL/users/1/profile
curl $API_URL/users/1/orders
curl $API_URL/orders/555
```

### 4. Frontend

El frontend sigue funcionando con Nginx:

```bash
docker run -d \
  --name frontend \
  --network mmg_net \
  -p 3000:80 \
  -v $(pwd)/../frontend:/usr/share/nginx/html \
  nginx:alpine
```

Actualiza `frontend/js/api.js`:

```js
// Antes:
const API_BASE = "http://localhost:8080";

// Después (usa tu API ID):
const API_BASE = "http://localhost:4566/<api-id>";
```

---

## Opción B — Docker Compose completo

```bash
cd iac/
docker compose up --build
```

Esto levanta MiniStack, Redis, ejecuta el deploy automáticamente y
sirve el frontend en http://localhost:3000.

---

## Teardown

```bash
# Solo infraestructura
python destroy.py

# Parar todos los contenedores
docker compose down
# o
docker stop ministack redis frontend && docker rm ministack redis frontend
```

---

## Comparación: antes vs. después

| Aspecto              | Antes (Docker Compose)        | Después (IaC + MiniStack)         |
|----------------------|-------------------------------|-----------------------------------|
| Gateway              | Nginx → FastAPI               | API Gateway v2 (AWS nativo)       |
| Cómputo              | FastAPI siempre corriendo     | Lambda (invocación por demanda)   |
| Base de datos        | dynamodb-local (puerto 8000)  | DynamoDB emulado por MiniStack    |
| Caché                | Redis standalone              | ElastiCache → Redis real          |
| Aprovisionamiento    | Bash scripts manuales         | `python deploy.py` (boto3)        |
| Portabilidad a AWS   | Requiere refactor             | Cambiar solo `endpoint_url`       |

## Migrar a AWS real

Cuando quieras pasar a AWS real, el único cambio necesario es
quitar `endpoint_url` de los clientes boto3 y usar credenciales reales:

```python
# Local (MiniStack)
boto3.client("dynamodb", endpoint_url="http://localhost:4566", ...)

# AWS real — simplemente omite endpoint_url
boto3.client("dynamodb", region_name="us-east-1")
```

El código de las Lambdas ya está preparado para esto mediante
la variable de entorno `DYNAMO_ENDPOINT`.
