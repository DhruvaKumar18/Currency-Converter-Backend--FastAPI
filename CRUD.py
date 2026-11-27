# Imports the FastAPI class from the fastapi package so we can build a web API.
from fastapi import FastAPI

# Calls FastAPI() to create the main application instance (`app`), which handles routing, validation, and OpenAPI docs.
app = FastAPI()

# in-memory store — resets every time the server restarts (that's OK for now)
# Initializes a Python dict mapping 3-letter currency codes (keys) to their value in INR (float values).
RATES_TO_INR = {"USD": 83.0, "EUR": 90.0, "GBP": 105.0}

# Calls app.get("/rates") as a decorator to register `list_rates` for HTTP GET requests to /rates.
# When requested, FastAPI calls list_rates() and automatically serializes the returned dict to JSON.
@app.get("/rates")                 # READ all
def list_rates():
    return RATES_TO_INR

# Calls app.get("/rates/{code}") to register `get_rate` for HTTP GET requests with a path parameter `code`.
# FastAPI extracts `{code}` from the URL, passes it as a str to get_rate(code), looks up RATES_TO_INR[code], and returns JSON.
@app.get("/rates/{code}")          # READ one
def get_rate(code: str):
    return {"code": code, "inr_per_unit": RATES_TO_INR[code]}

# Calls app.post("/rates") to register `create_rate` for HTTP POST requests to /rates.
# Because `code` and `inr_per_unit` are not in the URL path, FastAPI reads them from query parameters (e.g. ?code=JPY&inr_per_unit=0.55),
# converts `inr_per_unit` to float, stores the pair in RATES_TO_INR, and returns the created entry as JSON.
@app.post("/rates")                # CREATE
def create_rate(code: str, inr_per_unit: float):
    RATES_TO_INR[code] = inr_per_unit
    return {"code": code, "inr_per_unit": inr_per_unit}

# Calls app.put("/rates/{code}") to register `update_rate` for HTTP PUT requests to /rates/{code}.
# FastAPI takes `code` from the URL path and `inr_per_unit` from the query string, overwrites RATES_TO_INR[code], and returns the updated dict.
@app.put("/rates/{code}")          # UPDATE
def update_rate(code: str, inr_per_unit: float):
    RATES_TO_INR[code] = inr_per_unit
    return {"code": code, "inr_per_unit": inr_per_unit}

# Calls app.delete("/rates/{code}") to register `delete_rate` for HTTP DELETE requests to /rates/{code}.
# FastAPI extracts `code` from the URL path, removes that key from RATES_TO_INR via `del`, and returns confirmation JSON.
@app.delete("/rates/{code}")       # DELETE
def delete_rate(code: str):
    del RATES_TO_INR[code]
    return {"deleted": code}