from fastapi import APIRouter, HTTPException
from app.services import dynamo_service, redis_service
from app.models.schemas import Order
import uuid
from datetime import date

router = APIRouter()

@router.get("/{order_id}")
def get_order(order_id: str):
    def fetch_order():
        order = dynamo_service.get_order_detail(order_id)
        if not order:
            return None
        order["items"] = dynamo_service.get_order_items(order_id)
        return order

    data, source = redis_service.read_through(
        key=f"order:{order_id}",
        fetch_fn=fetch_order
    )
    if not data:
        raise HTTPException(status_code=404, detail="Order not found")
    return {"source": source, "data": data}

@router.post("/")
def create_order(order: Order):
    # Generar ID único para el pedido
    order_id = str(uuid.uuid4())[:8].upper()

    order_data = {
        "nombreCliente": order.clientId,
        "estadoPedido": "Pendiente",
        "fechaPedido": order.fechaPedido or str(date.today()),
        "direccionEnvio": order.direccionEnvio,
        "total": order.total,
        "items": [item.dict() for item in order.items]
    }

    dynamo_service.create_order(order.clientId, order_id, order_data)

    # Invalidar caché de pedidos del cliente para forzar recarga
    redis_service.delete_cached(f"orders:{order.clientId}")

    return {"message": "Pedido creado exitosamente", "orderId": order_id}