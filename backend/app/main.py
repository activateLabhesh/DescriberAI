from pathlib import Path
import os
import sys

if __name__ == "__main__":
    project_root = Path(__file__).resolve().parents[2]
    venv_dir = project_root / ".venv"
    venv_python = project_root / ".venv" / "bin" / "python"
    if venv_python.exists() and Path(sys.prefix) != venv_dir:
        os.execv(str(venv_python), [str(venv_python), __file__, *sys.argv[1:]])

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

if __package__ in {None, ""}:
    project_root = Path(__file__).resolve().parents[2]
    sys.path.append(str(project_root))
    os.chdir(project_root)
    __package__ = "backend.app"

from .api.chat import router as chat_router
from .api.documents import router as documents_router
from .api.upload import router as upload_router
from .config import get_settings
from .database import Base, engine


settings = get_settings()
Base.metadata.create_all(bind=engine)

app = FastAPI(title=settings.app_name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload_router)
app.include_router(chat_router)
app.include_router(documents_router)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
