from pydantic import BaseModel
from typing import Optional, List
from datetime import date

class UserProfile(BaseModel):
    clientId: str
    nombreCliente: str
    correo: str
    direccion: str

class OrderItem(BaseModel):
    itemId: str
    cantidadItem: int
    precioItem: float
    subtotal: float

class Order(BaseModel):
    orderId: str
    clientId: str
    estadoPedido: str
    fechaPedido: str
    direccionEnvio: str
    total: float
    items: Optional[List[OrderItem]] = []