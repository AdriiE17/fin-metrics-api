from collections import defaultdict
from datetime import date
from io import TextIOWrapper
from typing import Annotated, TextIO

from fastapi import FastAPI, HTTPException, UploadFile
from fin_metrics.loader import process_csv
from fin_metrics.metrics import MetricsReport, generate_report
from fin_metrics.utils.exceptions import InvalidDataError
from pydantic import BaseModel, Field

app = FastAPI(title="Financial Metrics API", version="0.1.0")

@app.get("/health")
async def health():
    return {"status": "ok", "version": "0.1.0"}


class TickerData(BaseModel):
    model_config = {
        "json_schema_extra": {
            "examples": [
                {
                    "ticker": "SPY",
                    "close_prices": {
                        "2026-12-10": 154.3,
                        "2026-12-11": 158.02,
                        "2026-12-12": 147.89
                    }
                }
            ]
        }
    }

    ticker: Annotated[str, Field(min_length=1)]
    close_prices: dict[date, Annotated[float, Field(gt=0)]]

@app.post("/api/v1/metrics")
async def get_report(ticker_data: TickerData) -> MetricsReport:
    try:
        report: MetricsReport = generate_report(
            {ticker_data.ticker.upper(): ticker_data.close_prices},
            ticker_data.ticker.upper(), 
        )
    except InvalidDataError as err:
        raise HTTPException(status_code=400, detail=str(err))
    return report


@app.post("/api/v1/metrics/upload")
async def get_metrics_from_csv(file: UploadFile) -> list[MetricsReport]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
                status_code=400,
                detail="File does not have the CSV extension."
        )
    try:
        file_text: TextIO = TextIOWrapper(file.file, encoding="utf-8")
        data: defaultdict[str, dict[date, float]] = process_csv(file_text)
        return [generate_report(data, ticker) for ticker in data]
    except UnicodeDecodeError:
        raise HTTPException(
                status_code=400,
                detail="malformed file."
        )
    except InvalidDataError as err:
        raise HTTPException(status_code=400, detail=str(err))
