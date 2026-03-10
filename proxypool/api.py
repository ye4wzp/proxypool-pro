"""
FastAPI REST API for ProxyPool Pro
"""

import logging
from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from .storage import ProxyStorage

logger = logging.getLogger("proxypool.api")

app = FastAPI(
    title="ProxyPool Pro",
    description="🚀 Modern Proxy Pool with Quality Scoring",
    version="2.0.0"
)

storage = ProxyStorage()


@app.get("/")
async def index():
    """API overview and usage guide"""
    return {
        "name": "ProxyPool Pro",
        "version": "2.0.0",
        "description": "Modern proxy pool with quality scoring",
        "endpoints": {
            "GET /get": "Get a random high-quality proxy",
            "GET /get_all": "Get all available proxies",
            "GET /count": "Get proxy pool statistics",
            "GET /delete?proxy=ip:port": "Delete a specific proxy",
            "GET /health": "Health check"
        }
    }


@app.get("/get")
async def get_proxy(
    protocol: str = Query(None, description="Filter by protocol: http/https/socks4/socks5")
):
    """Get a random proxy weighted by quality score"""
    proxy = storage.get_random(protocol=protocol)
    if proxy:
        return {
            "proxy": proxy["proxy"],
            "protocol": proxy["protocol"],
            "score": proxy["score"],
            "speed": proxy["speed"],
            "anonymity": proxy["anonymity"],
            "success_rate": _calc_success_rate(proxy)
        }
    return JSONResponse(
        status_code=404,
        content={"error": "No proxy available", "tip": "Pool may be empty, wait for fetching"}
    )


@app.get("/get_all")
async def get_all_proxies(
    protocol: str = Query(None, description="Filter by protocol")
):
    """Get all available proxies sorted by score"""
    proxies = storage.get_all(protocol=protocol)
    return {
        "count": len(proxies),
        "proxies": [
            {
                "proxy": p["proxy"],
                "protocol": p["protocol"],
                "score": p["score"],
                "speed": p["speed"],
                "anonymity": p["anonymity"],
                "success_rate": _calc_success_rate(p)
            }
            for p in proxies
        ]
    }


@app.get("/count")
async def get_count():
    """Get proxy pool statistics"""
    return storage.count()


@app.get("/delete")
async def delete_proxy(
    proxy: str = Query(..., description="Proxy to delete in ip:port format")
):
    """Delete a specific proxy"""
    if storage.delete(proxy):
        return {"message": f"Proxy {proxy} deleted"}
    return JSONResponse(
        status_code=404,
        content={"error": f"Proxy {proxy} not found"}
    )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    counts = storage.count()
    return {
        "status": "healthy",
        "total_proxies": counts["total"],
        "protocols": counts["protocols"]
    }


def _calc_success_rate(proxy_info: dict) -> str:
    """Calculate success rate percentage"""
    total = proxy_info.get("success_count", 0) + proxy_info.get("fail_count", 0)
    if total == 0:
        return "N/A"
    rate = proxy_info.get("success_count", 0) / total * 100
    return f"{rate:.1f}%"


def get_app() -> FastAPI:
    """Get the FastAPI app instance"""
    return app
