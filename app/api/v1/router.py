from fastapi import APIRouter
from app.api.v1.endpoints import knowledge

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(knowledge.router)