import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api import chat, console, eval

app = FastAPI(title="Dellivery NDR Rescue")

app.include_router(chat.router, prefix="/api/chat")
app.include_router(console.router, prefix="/api/console")

if os.getenv("ENABLE_EVAL") == "true":
    app.include_router(eval.router, prefix="/api/eval")


@app.get("/health")
def health():
    return {"ok": True}


app.mount("/", StaticFiles(directory="app/static", html=True), name="static")
