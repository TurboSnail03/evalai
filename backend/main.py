from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.api.routes import router
import threading

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup — warm up all models
    from app.model_preloader import preload_models
    thread = threading.Thread(target=preload_models, daemon=True)
    thread.start()
    yield
    # Shutdown — nothing to clean up

app = FastAPI(
    title="EvalAI",
    description="Automated Handwritten Answer Evaluation System",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)