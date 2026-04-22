# MiMercadoGlobal

Proyecto e-commerce con arquitectura NoSQL usando DynamoDB (Single Table Design) y Redis como capa de caché.

## Stack

- **Backend**: Python + FastAPI
- **Base de datos**: Amazon DynamoDB Local
- **Caché**: Redis
- **Frontend**: HTML + CSS + JS vanilla (servido por Nginx)
- **Infraestructura**: Docker Compose

## Cómo correr el proyecto

### 1. Levantar los servicios

```bash
cd infra
docker-compose up --build
```

### 2. Crear la tabla en DynamoDB

```bash
cd infra/dynamo
bash create_table.sh
```

### 3. Insertar datos de prueba

```bash
cd infra/seed
bash seed_data.sh
```

### 4. Abrir el frontend

Ir a: [http://localhost:3000/profile.html](http://localhost:3000/profile.html)

La API corre en: [http://localhost:8080](http://localhost:8080)

## Endpoints disponibles

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/users/{id}/profile` | Perfil del cliente |
| GET | `/users/{id}/orders` | Últimos 5 pedidos |
| GET | `/orders/{id}` | Detalle de un pedido con sus ítems |

## Diseño de la tabla (Single Table Design)

| PK | SK | Descripción |
|----|----|-------------|
| `CLI#1` | `CLIPERFIL#1` | Perfil del cliente |
| `CLI#1` | `CLIPED#555` | Pedido del cliente |
| `PED#555` | `PED-ITEM#1` | Ítem del pedido |
| `PED#555` | `PED-ITEM#2` | Ítem del pedido |