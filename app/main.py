from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator
from app.api import routes_auth, routes_predict
from app.middleware.logging_middleware import LoggingMiddleware
from app.core.exceptions import register_exception_handlers

app = FastAPI(title="Car Price Prediction API")


#link middleware to the app
app.add_middleware(LoggingMiddleware)

#link endpoints to the app
app.include_router(routes_auth.router, tags=["Auth"])
app.include_router(routes_predict.router, tags=["Predict"])

#monitoring using prometheus
Instrumentator().instrument(app).expose(app)

#custom exception handler
register_exception_handlers(app)