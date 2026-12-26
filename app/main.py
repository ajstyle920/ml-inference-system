import logging

from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from app.api import routes_auth, routes_health, routes_predict
from app.middleware.logging_middleware import LoggingMiddleware
from app.core.exceptions import register_exception_handlers

#without this, python hides INFO logs and our request logs never appear
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

app = FastAPI(title="Car Price Prediction API")


#link middleware to the app
app.add_middleware(LoggingMiddleware)

#link endpoints to the app
app.include_router(routes_auth.router, tags=["Auth"])
app.include_router(routes_predict.router, tags=["Predict"])
app.include_router(routes_health.router, tags=["Health"])

#monitoring using prometheus
Instrumentator().instrument(app).expose(app)

#custom exception handler
register_exception_handlers(app)