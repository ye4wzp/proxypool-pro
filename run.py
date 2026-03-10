#!/usr/bin/env python3
"""
ProxyPool Pro - Entry point
A modern proxy pool with quality scoring
"""

import sys
import logging
import argparse
import uvicorn
from proxypool.storage import ProxyStorage
from proxypool.scheduler import Scheduler
from proxypool import config

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("proxypool")


def main():
    parser = argparse.ArgumentParser(description="ProxyPool Pro - Modern Proxy Pool System")
    parser.add_argument("--host", default=config.API_HOST, help="API host")
    parser.add_argument("--port", type=int, default=config.API_PORT, help="API port")
    parser.add_argument("--fetch-only", action="store_true", help="Only fetch proxies once and exit")
    parser.add_argument("--validate-only", action="store_true", help="Only validate existing proxies")
    parser.add_argument("--count", action="store_true", help="Show proxy count and exit")

    args = parser.parse_args()
    storage = ProxyStorage()

    if args.count:
        counts = storage.count()
        print(f"\n📊 Proxy Pool Status:")
        print(f"  Total: {counts['total']}")
        for proto, info in counts.get("protocols", {}).items():
            print(f"  {proto}: {info['count']} (avg score: {info['avg_score']})")
        return

    if args.fetch_only:
        scheduler = Scheduler(storage)
        scheduler._fetch_proxies()
        counts = storage.count()
        print(f"\n📊 Pool now has {counts['total']} proxies")
        return

    if args.validate_only:
        scheduler = Scheduler(storage)
        scheduler._validate_proxies()
        counts = storage.count()
        print(f"\n📊 Pool now has {counts['total']} valid proxies")
        return

    # Full server mode: start scheduler + API
    print("""
    ╔═══════════════════════════════════════╗
    ║        🚀 ProxyPool Pro v2.0         ║
    ║   Modern Proxy Pool with Scoring     ║
    ╚═══════════════════════════════════════╝
    """)

    scheduler = Scheduler(storage)
    scheduler.start()

    logger.info(f"🌐 API starting at http://{args.host}:{args.port}")
    logger.info(f"📖 Docs available at http://{args.host}:{args.port}/docs")

    try:
        uvicorn.run(
            "proxypool.api:app",
            host=args.host,
            port=args.port,
            log_level="info"
        )
    except KeyboardInterrupt:
        scheduler.stop()
        logger.info("ProxyPool Pro stopped.")


if __name__ == "__main__":
    main()
