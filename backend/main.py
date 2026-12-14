import asyncio, time
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import httpx
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from . import store
from .scoring import resilience_score

URLS={"catalog":"http://catalog:8001","orders":"http://orders:8002","payments":"http://payments:8003"}
REQUESTS=Counter("chaoslab_requests_total","Control plane requests",["route","result"])
ORDER_TIME=Histogram("chaoslab_order_latency_seconds","Order workflow duration")

@asynccontextmanager
async def lifespan(app):
    store.init(); store.log("system","ChaosLab control plane started"); yield
app=FastAPI(title="ChaosLab API",version="1.0.0",lifespan=lifespan)
app.mount("/static",StaticFiles(directory="frontend"),name="static")

class Experiment(BaseModel):
    service:str=Field(pattern="^(catalog|orders|payments)$")
    fault:str=Field(pattern="^(latency|http_error|dependency_down)$")
    duration_seconds:int=Field(default=30,ge=5,le=300)
    intensity:int=Field(default=1000,ge=1,le=10000)
class Order(BaseModel):
    product_id:str="SKU-1"
    quantity:int=Field(default=1,ge=1,le=20)

async def call(service,method="GET",path="/health",body=None):
    async with httpx.AsyncClient(timeout=5) as c: return await c.request(method,URLS[service]+path,json=body)

@app.get("/")
def home(): return FileResponse("frontend/index.html")
@app.get("/api/health")
async def health():
    out={"control_plane":"healthy","services":{}}
    for s in URLS:
        try: out["services"][s]="healthy" if (await call(s)).status_code==200 else "degraded"
        except Exception: out["services"][s]="unreachable"
    return out
@app.get("/api/services")
async def services():
    rows=[]
    for s in URLS:
        try:
            r=await call(s); rows.append({"name":s,"status":"healthy" if r.status_code==200 else "degraded","details":r.json()})
        except Exception as e: rows.append({"name":s,"status":"unreachable","details":{"error":str(e)}})
    return rows
@app.post("/api/orders")
async def order(o:Order):
    started=time.monotonic()
    try:
        p=await call("catalog",path="/products/"+o.product_id)
        if p.status_code!=200: raise HTTPException(502,"Catalog lookup failed")
        pay=await call("payments","POST","/charge",{"amount":p.json()["price"]*o.quantity})
        if pay.status_code!=200: raise HTTPException(502,"Payment failed; order not created")
        result=await call("orders","POST","/orders",{"product_id":o.product_id,"quantity":o.quantity,"payment_id":pay.json()["payment_id"]})
        if result.status_code!=200: raise HTTPException(502,"Order service failed")
        REQUESTS.labels("order","success").inc(); store.log("order","Order completed","orders",result.json()); return result.json()
    except HTTPException as e:
        REQUESTS.labels("order","failure").inc(); store.log("error",str(e.detail),"orders"); raise
    except Exception as e:
        REQUESTS.labels("order","failure").inc(); store.log("error",str(e),"orders"); raise HTTPException(502,str(e))
    finally: ORDER_TIME.observe(time.monotonic()-started)
@app.post("/api/chaos/experiments")
async def experiment(x:Experiment):
    eid=store.new_experiment(x.service,x.fault,x.duration_seconds,x.intensity)
    try:
        r=await call(x.service,"POST","/admin/fault",{"fault":x.fault,"intensity":x.intensity,"duration_seconds":x.duration_seconds})
        if r.status_code!=200: raise HTTPException(502,"Service refused fault injection")
        store.log("chaos",f"Injected {x.fault} for {x.duration_seconds}s",x.service,{"experiment_id":eid})
        asyncio.create_task(expire(x.service,x.duration_seconds,eid))
        REQUESTS.labels("experiment","success").inc()
        return {"experiment_id":eid,"status":"running","service":x.service,"fault":x.fault,"duration_seconds":x.duration_seconds}
    except Exception as e:
        store.finish(eid,"failed",str(e))
        if isinstance(e,HTTPException): raise
        raise HTTPException(502,str(e))
async def expire(service,duration,eid):
    await asyncio.sleep(duration)
    try:
        await call(service,"POST","/admin/clear"); store.finish(eid,"completed","Automatically cleared")
        store.log("recovery",f"{service} fault auto-cleared",service,{"experiment_id":eid})
    except Exception as e: store.finish(eid,"recovery_failed",str(e)); store.log("error",str(e),service)
@app.post("/api/chaos/clear")
async def clear():
    results=[]
    for s in URLS:
        try: r=await call(s,"POST","/admin/clear"); results.append({"service":s,"cleared":r.status_code==200})
        except Exception: results.append({"service":s,"cleared":False})
    store.log("recovery","Manual clear-all",metadata={"results":results}); return {"results":results}
@app.get("/api/events")
def events(limit:int=50): return store.get_events(max(1,min(limit,200)))
@app.get("/api/experiments")
def experiments(limit:int=30): return store.get_experiments(max(1,min(limit,100)))

@app.get("/api/reports/latest")
async def report():
    from datetime import datetime, timezone

    h = await health()
    vals = list(h["services"].values())
    n = len(vals)
    good = sum(v == "healthy" for v in vals)

    availability_rate = good / n if n else 0.0

    # Count the most recent 50 recorded order attempts.
    events = store.get_events(5000)
    order_events = [
        e for e in events
        if e["service"] == "orders"
        and e["kind"] in ("order", "error")
    ][:50]

    total_orders = len(order_events)
    successful_orders = sum(e["kind"] == "order" for e in order_events)

    request_success_rate = (
        successful_orders / total_orders if total_orders else 1.0
    )

    # Match experiment injection and recovery events by experiment ID.
    experiments = store.get_experiments(100)
    injected_at = {}
    recovered_at = {}

    for event in reversed(events):
        metadata = event.get("metadata") or {}
        eid = metadata.get("experiment_id")

        if eid is None:
            continue

        if event["kind"] == "chaos":
            injected_at[eid] = event["at"]
        elif event["kind"] == "recovery":
            recovered_at[eid] = event["at"]

    recovery_samples = []
    now = datetime.now(timezone.utc)

    for experiment in experiments:
        eid = experiment["id"]
        status = experiment["status"]

        if eid in injected_at and eid in recovered_at:
            started = datetime.fromisoformat(injected_at[eid])
            recovered = datetime.fromisoformat(recovered_at[eid])
            seconds = max(0.0, (recovered - started).total_seconds())
            recovery_samples.append(seconds)

        elif status == "running":
            started_value = experiment["at"]
            started = datetime.fromisoformat(started_value)
            seconds = max(0.0, (now - started).total_seconds())
            recovery_samples.append(seconds)

        elif status == "recovery_failed":
            recovery_samples.append(60.0)

    recovery_seconds = (
        sum(recovery_samples) / len(recovery_samples)
        if recovery_samples
        else (60.0 if experiments else 0.0)
    )

    # Completed experiments count as recovered.
    experiment_recovery_rate = (
        sum(e["status"] == "completed" for e in experiments) / len(experiments)
        if experiments else 1.0
    )

    score = resilience_score(
        request_success_rate,
        availability_rate,
        recovery_seconds,
        experiment_recovery_rate,
    )

    interpretation = (
        "Excellent" if score >= 85
        else "Good" if score >= 60
        else "Needs improvement"
    )

    return {
        "resilience_score": score,
        "healthy_services": good,
        "total_services": n,
        "service_status": h["services"],
        "interpretation": interpretation,
        "request_success_rate": round(request_success_rate * 100, 2),
        "successful_orders": successful_orders,
        "total_orders": total_orders,
        "average_recovery_seconds": round(recovery_seconds, 2),
        "experiment_recovery_rate": round(experiment_recovery_rate * 100, 2),
        "total_experiments": len(experiments),
    }

@app.get("/metrics")
def metrics(): return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
