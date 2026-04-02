from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

import tase_client

app = FastAPI(title="TASE Scanner")
app.mount("/static", StaticFiles(directory="static"), name="static")

VALID_PERIODS = {"1h", "4h", "today", "1w", "1m"}


@app.get("/", response_class=HTMLResponse)
async def root():
    return Path("static/index.html").read_text()


@app.get("/api/stocks")
async def get_stocks(
    n: int = Query(default=10, ge=1, le=500),
    period: str = Query(default="today"),
):
    if period not in VALID_PERIODS:
        raise HTTPException(
            400, f"Invalid period. Choose from: {', '.join(VALID_PERIODS)}"
        )
    try:
        stocks = tase_client.get_stocks_with_change(period)
    except Exception as e:
        raise HTTPException(502, f"Data error: {e}")
    return {"period": period, "total": len(stocks), "stocks": stocks[:n]}


@app.get("/api/indexes")
async def get_indexes(
    period: str = Query(default="today"),
):
    if period not in VALID_PERIODS:
        raise HTTPException(
            400, f"Invalid period. Choose from: {', '.join(VALID_PERIODS)}"
        )
    try:
        indexes = tase_client.get_indexes_with_change(period)
    except Exception as e:
        raise HTTPException(502, f"Data error: {e}")
    return {"period": period, "indexes": indexes}
