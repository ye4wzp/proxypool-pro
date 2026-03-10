"""
Scheduler - Manages automatic proxy fetching and validation
"""

import time
import threading
import logging
from .storage import ProxyStorage
from .fetcher import ProxyFetcher
from .validator import ProxyValidator
from . import config

logger = logging.getLogger("proxypool.scheduler")


class Scheduler:
    """Manages periodic proxy fetching and validation"""

    def __init__(self, storage: ProxyStorage = None):
        self.storage = storage or ProxyStorage()
        self.validator = ProxyValidator(self.storage)
        self._running = False
        self._threads = []

    def _fetch_proxies(self):
        """Fetch new proxies from all sources"""
        logger.info("🔍 Starting proxy fetch...")
        added = 0
        total = 0
        for proxy, protocol in ProxyFetcher.fetch_all():
            total += 1
            if self.storage.add(proxy, protocol, source="auto"):
                added += 1
        logger.info(f"✅ Fetch complete: {added} new proxies added (total scanned: {total})")
        return added

    def _validate_proxies(self):
        """Validate all proxies in storage"""
        logger.info("🔄 Starting proxy validation...")
        stats = self.validator.validate_all()
        logger.info(
            f"✅ Validation complete: "
            f"{stats.get('valid', 0)}/{stats.get('total', 0)} valid, "
            f"{stats.get('cleaned', 0)} removed"
        )
        return stats

    def _fetch_loop(self):
        """Continuous fetch loop"""
        while self._running:
            try:
                self._fetch_proxies()
            except Exception as e:
                logger.error(f"Fetch error: {e}")
            time.sleep(config.FETCH_INTERVAL)

    def _validate_loop(self):
        """Continuous validation loop"""
        # Wait a bit for initial fetch
        time.sleep(30)
        while self._running:
            try:
                self._validate_proxies()
            except Exception as e:
                logger.error(f"Validation error: {e}")
            time.sleep(config.VALIDATE_INTERVAL)

    def start(self):
        """Start the scheduler with fetch and validation loops"""
        if self._running:
            logger.warning("Scheduler already running")
            return

        self._running = True

        # Do initial fetch
        self._fetch_proxies()

        # Start background threads
        fetch_thread = threading.Thread(target=self._fetch_loop, daemon=True, name="fetcher")
        validate_thread = threading.Thread(target=self._validate_loop, daemon=True, name="validator")

        self._threads = [fetch_thread, validate_thread]
        for t in self._threads:
            t.start()

        logger.info(
            f"📡 Scheduler started (fetch every {config.FETCH_INTERVAL}s, "
            f"validate every {config.VALIDATE_INTERVAL}s)"
        )

    def stop(self):
        """Stop the scheduler"""
        self._running = False
        for t in self._threads:
            t.join(timeout=5)
        logger.info("Scheduler stopped")

    def run_once(self):
        """Run a single fetch + validate cycle"""
        self._fetch_proxies()
        self._validate_proxies()
        counts = self.storage.count()
        logger.info(f"📊 Pool status: {counts}")
        return counts
