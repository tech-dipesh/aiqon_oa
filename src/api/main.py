from typing import Literal

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from src.data.config import PORTS
from src.model.predict import defaults, predict

app = FastAPI()

class Query(BaseModel):
    port: Literal[tuple(PORTS)]
    queue_now: float | None = Field(None, ge=0, le=200)
    arrivals_24h: float | None = Field(None, ge=0, le=200)
    utilization: float | None = Field(None, ge=0, le=2)
    wind: float | None = Field(None, ge=0, le=60)
    wave: float | None = Field(None, ge=0, le=15)

@app.exception_handler(FileNotFoundError)
def no_model(_req: Request, _err: FileNotFoundError):
    return JSONResponse({"error": "no trained model yet, run: uv run train"}, status_code=503)

@app.get("/defaults")
def get_defaults():
    return defaults()

@app.post("/predict")
def post_predict(q: Query):
    return predict(q.port, q.model_dump(exclude={"port"}, exclude_none=True))

def dev():
    uvicorn.run("src.api.main:app", reload=True)
