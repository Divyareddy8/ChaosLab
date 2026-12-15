import time, threading, asyncio, os, json, urllib.request
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, JSONResponse
from pydantic import BaseModel, Field
from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST

LOCK = threading.Lock()
FAULT = {"kind": None, "intensity": 0, "until": 0}

REQ = Counter("service_requests_total", "Service requests", ["service", "result"])
ACTIVE = Gauge("chaos_fault_active", "Active injected fault", ["service", "fault"])


def send_log(payload):
    endpoint = os.getenv("LOGSTASH_URL")
    if not endpoint:
        return
    try:
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST"
        )
        urllib.request.urlopen(req, timeout=0.5).close()
    except Exception:
        pass


class Fault(BaseModel):
    fault: str = Field(pattern="^(latency|http_error|dependency_down)$")
    intensity: int = Field(default=1000, ge=1, le=10000)
    duration_seconds: int = Field(default=30, ge=5, le=300)


def make_app(name):
    app = FastAPI(title=name.title() + " service")

    @app.get("/health")
    def health():
        return {
            "service": name,
            "status": "healthy",
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

    @app.post("/admin/fault")
    def inject(f: Fault):
        with LOCK:
            FAULT.update(
                kind=f.fault,
                intensity=f.intensity,
                until=time.time() + f.duration_seconds
            )
            ACTIVE.labels(name, f.fault).set(1)
        return {"injected": True, "fault": f.fault}

    @app.post("/admin/clear")
    def clear():
        with LOCK:
            old = FAULT["kind"]
            if old:
                ACTIVE.labels(name, old).set(0)
            FAULT.update(kind=None, intensity=0, until=0)
        return {"cleared": True}

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

    @app.middleware("http")
    async def chaos(request, call_next):
        started = time.time()
        status_code = 500

        try:
            if request.url.path.startswith("/admin") or request.url.path in ("/health", "/metrics"):
                response = await call_next(request)
                status_code = response.status_code
                return response

            with LOCK:
                kind = FAULT["kind"]
                intensity = FAULT["intensity"]
                until = FAULT["until"]

                if kind and time.time() >= until:
                    ACTIVE.labels(name, kind).set(0)
                    FAULT.update(kind=None, intensity=0, until=0)
                    kind = None

            if kind == "latency":
                await asyncio.sleep(intensity / 1000)

            if kind in ("http_error", "dependency_down"):
                REQ.labels(name, "failure").inc()
                status_code = 503
                return JSONResponse(
                    status_code=503,
                    content={"detail": "ChaosLab injected " + kind + " fault"}
                )

            response = await call_next(request)
            status_code = response.status_code
            REQ.labels(
                name,
                "success" if status_code < 500 else "failure"
            ).inc()
            return response

        finally:
            payload = {
                "@timestamp": datetime.now(timezone.utc).isoformat(),
                "kind": "application_request",
                "service": name,
                "level": "ERROR" if status_code >= 500 else "INFO",
                "message": f"{request.method} {request.url.path} returned {status_code}",
                "status_code": status_code,
                "method": request.method,
                "path": request.url.path,
                "duration_ms": round((time.time() - started) * 1000, 2)
            }
            await asyncio.to_thread(send_log, payload)

    return app
