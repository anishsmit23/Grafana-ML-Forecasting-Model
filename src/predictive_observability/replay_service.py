"""Private replay endpoint for original fixtures or explicitly verified BGL files."""

import os
from typing import Any, Literal, cast

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from predictive_observability.domain import LogRecord

app = FastAPI(title="Private replay endpoint", version="0.1.0")
received: list[LogRecord] = []


class ReplayRecord(BaseModel):
    timestamp: Any
    service: str
    level: str = "INFO"
    event: str | None = None
    message: str


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "healthy", "mode": "private", "received": len(received)}


@app.post("/replay")
def replay(record: ReplayRecord) -> dict[str, Any]:
    try:
        normalized = LogRecord(
            timestamp=record.timestamp,
            service=record.service,
            level=cast(
                Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
                record.level.upper(),
            ),
            event=record.event,
            message=record.message,
            raw_message=record.message,
        )
    except Exception as exc:
        raise HTTPException(422, f"Invalid replay record: {exc}") from None
    received.append(normalized)
    return {"accepted": True, "received": len(received)}


def main() -> None:
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8080")), access_log=False)


if __name__ == "__main__":
    main()
