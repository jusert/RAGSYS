from fastapi import FastAPI
from app.api.v1.router import router

app = FastAPI(title="FastAPI Project")

@app.get("/")
async def root():
    return {"message": "hello fastapi"}

app.include_router(router, prefix="/api/v1")
