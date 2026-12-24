from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from typing import Literal
from ..db import engine,sql
from .. import ROOT,require_synthetic

app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
dist=ROOT/"web/dist"
ORIGIN="http://127.0.0.1:8761"
@app.middleware("http")
async def local(request:Request,call_next):
    require_synthetic("fixture")
    if request.headers.get("host")!="127.0.0.1:8761" or request.headers.get("origin",ORIGIN)!=ORIGIN or (request.method!="GET" and request.headers.get("origin")!=ORIGIN):
        return JSONResponse({"detail":"Loopback only"},403)
    if request.url.query or not request.headers.get("content-length","0").isdigit() or int(request.headers.get("content-length","0"))>8192 or "transfer-encoding" in request.headers:
        return JSONResponse({"detail":"Unsupported request"},400)
    try:
        response=await call_next(request)
    except Exception:
        from ..identity import context
        try:
            with context(request.cookies.get("dc")) as (c,u):
                sql(c,"insert into runtime_error(tenant) values(dc_tenant())")
        except Exception:
            # Keep failures observable without logging a token, request or traceback.
            import logging
            logging.getLogger("delaycue").warning("Scoped error counter unavailable")
        response=JSONResponse({"detail":"Local service unavailable. Retry or hand off."},503)
    response.headers.update({"Content-Security-Policy":"default-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'","Cache-Control":"no-store","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","Permissions-Policy":"camera=(), microphone=(), geolocation=()"})
    return response

@app.exception_handler(RequestValidationError)
async def invalid(request,exc):
    return JSONResponse({"detail":"Check the required fields and lengths."},422)

class Health(BaseModel):
    status:Literal["ok"]="ok"
    mode:Literal["synthetic"]="synthetic"

@app.get("/api/health")
def health()->Health:
    with engine.begin() as c: sql(c,"select installed from installation").scalar_one()
    return Health()

@app.get("/")
def index():return FileResponse(dist/"index.html")
@app.get("/brand/delaycue-logo.png")
def logo():return FileResponse(ROOT/"assets/brand/delaycue-logo.png")
@app.get("/brand/delaycue-icon.png")
def icon():return FileResponse(ROOT/"assets/brand/delaycue-icon.png")
app.mount("/assets",StaticFiles(directory=dist/"assets",check_dir=False))

from ..identity import router as users
app.include_router(users)
from .risk import router as risk
app.include_router(risk)
from .cases import router as cases
app.include_router(cases)
from .knowledge import router as knowledge
app.include_router(knowledge)
from ..memory.performance import router as metrics
app.include_router(metrics)
from .operations import router as operations
app.include_router(operations)
from .evaluation import router as evaluation
app.include_router(evaluation)
