import time, threading, asyncio
from datetime import datetime,timezone
from fastapi import FastAPI,HTTPException
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel,Field
from prometheus_client import Counter,Gauge,generate_latest,CONTENT_TYPE_LATEST
LOCK=threading.Lock(); FAULT={"kind":None,"intensity":0,"until":0}
REQ=Counter("service_requests_total","Service requests",["service","result"])
ACTIVE=Gauge("chaos_fault_active","Active injected fault",["service","fault"])
class Fault(BaseModel):
    fault:str=Field(pattern="^(latency|http_error|dependency_down)$")
    intensity:int=Field(default=1000,ge=1,le=10000)
    duration_seconds:int=Field(default=30,ge=5,le=300)
def make_app(name):
    app=FastAPI(title=name.title()+" service")
    @app.get("/health")
    def health(): return {"service":name,"status":"healthy","timestamp":datetime.now(timezone.utc).isoformat()}
    @app.post("/admin/fault")
    def inject(f:Fault):
        with LOCK:
            FAULT.update(kind=f.fault,intensity=f.intensity,until=time.time()+f.duration_seconds)
            ACTIVE.labels(name,f.fault).set(1)
        return {"injected":True,"fault":f.fault}
    @app.post("/admin/clear")
    def clear():
        with LOCK:
            old=FAULT["kind"]
            if old: ACTIVE.labels(name,old).set(0)
            FAULT.update(kind=None,intensity=0,until=0)
        return {"cleared":True}
    @app.get("/metrics")
    def metrics(): return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
    @app.middleware("http")
    async def chaos(request,call_next):
        if request.url.path.startswith("/admin") or request.url.path in ("/health","/metrics"): return await call_next(request)
        with LOCK:
            kind,intensity,until=FAULT["kind"],FAULT["intensity"],FAULT["until"]
            if kind and time.time()>=until:
                ACTIVE.labels(name,kind).set(0); FAULT.update(kind=None,intensity=0,until=0); kind=None
        if kind=="latency": await asyncio.sleep(intensity/1000)
        if kind in ("http_error","dependency_down"):
            REQ.labels(name,"failure").inc(); return JSONResponse(status_code=503,content={"detail":"ChaosLab injected "+kind+" fault"})
        response=await call_next(request); REQ.labels(name,"success" if response.status_code<500 else "failure").inc(); return response
    return app
