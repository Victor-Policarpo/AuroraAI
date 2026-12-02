from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from app.api.v1.router import api_router
from app.knowledge.embeddings import get_embeddings
from app.llm.llm_factory import get_llm


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_llm()
    get_embeddings()
    yield

app = FastAPI(title="AuroraAI Support Service", version="1.0.0", lifespan=lifespan)
app.include_router(api_router)