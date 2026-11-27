from fastapi.openapi.utils import status_code_ranges
from decimal import Decimal
from enum import Enum
from uuid import UUID, uuid4

from fastapi import FastAPI, Query, status, HTTPException, UploadFile
from pydantic import BaseModel, Field

app = FastAPI()


# --- Enums & In-Memory Store ---

class Currency(str, Enum):
    usd = "USD"
    eur = "EUR"
    gbp = "GBP"
    jpy = "JPY"
    aud = "AUD"
    cad = "CAD"
    chf = "CHF"
    aed = "AED"
    sgd = "SGD"
    cny = "CNY"


RATES_TO_INR = {
    "USD": 83.0,
    "EUR": 90.0,
    "GBP": 105.0,
    "JPY": 0.55,
    "AUD": 55.0,
    "CAD": 61.0,
    "CHF": 94.0,
    "AED": 22.6,
    "SGD": 62.0,
    "CNY": 11.5,
}


# --- Pydantic Models ---

# one model field — several constraints + metadata stacked together
class RateIn(BaseModel):
    code: str = Field(
        min_length=3,
        max_length=3,
        pattern="^[A-Z]{3}$",
        description="ISO currency code, e.g. USD",
    )
    inr_per_unit: float = Field(gt=0, le=100_000, description="Rate in INR")


class ConversionRequest(BaseModel):
    amount: float = Field(gt=0, description="Amount in INR")
    to: Currency = Currency.usd


class ConversionResult(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    amount_inr: Decimal
    to: Currency
    convert: Decimal


# --- Rate CRUD Endpoints ---

# Calls app.get("/rates") to register `list_rates` for HTTP GET requests to /rates.
# Uses Query() to validate the optional `limit` query parameter (1..100, default 10), slices RATES_TO_INR.items(),
# and returns the total count along with the list of rate objects.
@app.get("/rates")
def list_rates(
    limit: int = Query(
        default=10,
        ge=1,
        le=100,
        description="How many to return",
    )
):
    return {
        "total": len(RATES_TO_INR),
        "rates": [
            {"code": code, "inr_per_unit": rate}
            for code, rate in list(RATES_TO_INR.items())[:limit]
        ],
    }


# Calls app.get("/rates/{code}") to register `get_rate` for HTTP GET requests with a path parameter `code`.
# Normalizes `code` to uppercase with code.upper(), looks up its INR rate in `RATES_TO_INR`, and returns it as JSON.
@app.get("/rates/{code}")          # READ one
def get_rate(code: str):
    if code not in RATES_TO_INR:
        raise HTTPException(status_code= 404, detail= "rate not found")
    return {"code":code, "inr_per_unit": RATES_TO_INR[code]}


# Calls app.post("/rates") to register `create_rate` for HTTP POST requests to /rates.
# Reads `code` and `inr_per_unit` from query parameters, stores the new rate in `RATES_TO_INR`, and returns the saved entry.
@app.post("/rates", status_code=status.HTTP_201_CREATED)   # created a new resource
def create_rate(rate: RateIn):
    RATES_TO_INR[rate.code] = rate.inr_per_unit
    return rate


# Calls app.put("/rates/{code}") to register `update_rate` for HTTP PUT requests to /rates/{code}.
# Takes `code` from the URL path and `inr_per_unit` from the query string, updates `RATES_TO_INR[code]`, and returns the updated entry.
@app.put("/rates/{code}")          # UPDATE
def update_rate(code: str, inr_per_unit: float):
    RATES_TO_INR[code] = inr_per_unit
    return {"code": code, "inr_per_unit": inr_per_unit}


# Calls app.delete("/rates/{code}") to register `delete_rate` for HTTP DELETE requests to /rates/{code}.
# Extracts `code` from the URL path, removes the entry from `RATES_TO_INR` using `del`, and returns the deleted code.
@app.delete("/rates/{code}", status_code=status.HTTP_204_NO_CONTENT)   # success, no body to return
def delete_rate(code: str):
    RATES_TO_INR.pop(code, None)
    return None


# --- Conversion Endpoints ---

# Calls app.get("/convert") to register `convert` for HTTP GET requests to /convert.
# Validates `amount` (> 0) with Query() and `to` against the `Currency` enum (default USD), then returns the rounded converted amount.
@app.get("/convert")
def convert(
    amount: float = Query(gt=0, description="Amount in INR"),
    to: Currency = Currency.usd,
):
    return {
        "amount_inr": amount,
        "to": to,
        "converted": round(amount / RATES_TO_INR[to], 2),
    }


# Calls app.post("/convert") to register `create_conversion` for HTTP POST requests to /convert.
# Parses and validates the JSON body into `ConversionRequest`, divides `req.amount` by the target currency's INR rate,
# rounds to 2 decimal places using round(), and returns the conversion result as JSON.
@app.post("/convert")
def create_conversion(req: ConversionRequest):
    converted = round(req.amount / RATES_TO_INR[req.to], 2)
    return {"amount_inr": req.amount, "to": req.to, "converted": converted}


# Calls app.post("/convert", response_model=ConversionResult) to register `create_conversion` with a response schema.
# Uses Decimal() and .quantize(Decimal("0.01")) for exact fixed-point rounding, then constructs and returns a `ConversionResult` model.
@app.post("/convert", response_model=ConversionResult)
def create_conversion(req: ConversionRequest):
    rate = Decimal(str(RATES_TO_INR[req.to]))
    converted = (req.amount / rate).quantize(Decimal("0.01"))
    return ConversionResult(amount_inr=req.amount, to=req.to, converted=converted)