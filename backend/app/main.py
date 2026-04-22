from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes import users, orders

app = FastAPI(title="MiMercadoGlobal API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(users.router, prefix="/users", tags=["Users"])
app.include_router(orders.router, prefix="/orders", tags=["Orders"])

@app.get("/")
def root():
    return {"message": "API running"}