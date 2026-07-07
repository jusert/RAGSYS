from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.sqlite import init_db
from app.routers import cases, chat, feedback, health, search, vision, workflows


settings = get_settings()
app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


app.include_router(health.router, prefix="/api", tags=["系统状态"])
app.include_router(search.router, prefix="/api/search", tags=["知识检索"])
app.include_router(chat.router, prefix="/api/chat", tags=["智能问答"])
app.include_router(vision.router, prefix="/api/vision", tags=["图片诊断"])
app.include_router(workflows.router, prefix="/api/workflows", tags=["标准作业"])
app.include_router(cases.router, prefix="/api/cases", tags=["案例沉淀"])
app.include_router(feedback.router, prefix="/api/feedback", tags=["反馈修正"])

