"""
Async Proxy Validator - Validates proxies using aiohttp for high concurrency
"""

import asyncio
import time
import logging
import aiohttp
from . import config

logger = logging.getLogger("proxypool.validator")


class ProxyValidator:
    """Validates proxies asynchronously with quality scoring"""

    def __init__(self, storage):
        self.storage = storage

    async def _validate_single(self, session: aiohttp.ClientSession,
                                proxy_info: dict) -> dict:
        """Validate a single proxy and return result"""
        proxy = proxy_info["proxy"]
        protocol = proxy_info.get("protocol", "http")
        proxy_url = f"{protocol}://{proxy}"

        result = {
            "proxy": proxy,
            "success": False,
            "speed": 0,
            "anonymity": "unknown"
        }

        try:
            start = time.time()
            async with session.get(
                config.VALIDATE_URL,
                proxy=proxy_url,
                timeout=aiohttp.ClientTimeout(total=config.VALIDATE_TIMEOUT),
                ssl=False
            ) as resp:
                if resp.status == 200:
                    result["speed"] = round(time.time() - start, 2)
                    result["success"] = True

                    # Try to detect anonymity
                    try:
                        data = await resp.json()
                        origin = data.get("origin", "")
                        ip_part = proxy.split(":")[0]
                        if ip_part in origin:
                            result["anonymity"] = "transparent"
                        else:
                            result["anonymity"] = "anonymous"
                    except Exception:
                        result["anonymity"] = "unknown"

        except asyncio.TimeoutError:
            logger.debug(f"Timeout: {proxy}")
        except aiohttp.ClientProxyConnectionError:
            logger.debug(f"Proxy connection error: {proxy}")
        except aiohttp.ClientError as e:
            logger.debug(f"Client error for {proxy}: {type(e).__name__}")
        except Exception as e:
            logger.debug(f"Unexpected error for {proxy}: {e}")

        return result

    async def validate_batch(self, proxies: list[dict]) -> dict:
        """Validate a batch of proxies concurrently"""
        semaphore = asyncio.Semaphore(config.MAX_CONCURRENT_VALIDATIONS)
        stats = {"total": len(proxies), "valid": 0, "invalid": 0}

        async def validate_with_semaphore(proxy_info):
            async with semaphore:
                return await self._validate_single(session, proxy_info)

        connector = aiohttp.TCPConnector(limit=config.MAX_CONCURRENT_VALIDATIONS)
        async with aiohttp.ClientSession(connector=connector) as session:
            tasks = [validate_with_semaphore(p) for p in proxies]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, Exception):
                    continue
                if result["success"]:
                    stats["valid"] += 1
                    self.storage.update_score(
                        result["proxy"],
                        success=True,
                        speed=result["speed"],
                        anonymity=result["anonymity"]
                    )
                else:
                    stats["invalid"] += 1
                    self.storage.update_score(
                        result["proxy"],
                        success=False
                    )

        return stats

    def validate_all(self) -> dict:
        """Validate all proxies in storage (sync wrapper)"""
        proxies = self.storage.get_all_for_validation()
        if not proxies:
            logger.info("No proxies to validate")
            return {"total": 0, "valid": 0, "invalid": 0}

        logger.info(f"Validating {len(proxies)} proxies...")
        loop = asyncio.new_event_loop()
        try:
            stats = loop.run_until_complete(self.validate_batch(proxies))
        finally:
            loop.close()

        # Cleanup dead proxies
        cleaned = self.storage.cleanup()
        stats["cleaned"] = cleaned

        logger.info(
            f"Validation complete: {stats['valid']}/{stats['total']} valid, "
            f"{cleaned} removed"
        )
        return stats
