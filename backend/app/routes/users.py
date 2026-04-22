from fastapi import APIRouter, HTTPException
from app.services import dynamo_service, redis_service

router = APIRouter()

@router.get("/{client_id}/profile")
def get_profile(client_id: str):
    data, source = redis_service.read_through(
        key=f"profile:{client_id}",
        fetch_fn=lambda: dynamo_service.get_user_profile(client_id)
    )
    if not data:
        raise HTTPException(status_code=404, detail="User not found")
    return {"source": source, "data": data}

@router.get("/{client_id}/orders")
def get_orders(client_id: str):
    data, source = redis_service.read_through(
        key=f"orders:{client_id}",
        fetch_fn=lambda: dynamo_service.get_last_orders(client_id)
    )
    return {"source": source, "data": data}