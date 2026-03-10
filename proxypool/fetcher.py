"""
Proxy Fetcher - Scrapes free proxies from multiple sources
"""

import re
import logging
import requests
from typing import Generator

logger = logging.getLogger("proxypool.fetcher")


class ProxyFetcher:
    """Fetches free proxies from multiple public sources"""

    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36"
    }

    @staticmethod
    def fetch_from_free_proxy_list() -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from free-proxy-list.net"""
        try:
            url = "https://free-proxy-list.net/"
            resp = requests.get(url, headers=ProxyFetcher.HEADERS, timeout=15)
            pattern = r'(\d+\.\d+\.\d+\.\d+)\s*</td>\s*<td>\s*(\d+)\s*</td>\s*<td>[^<]*</td>\s*<td>[^<]*</td>\s*<td>(yes|no)'
            matches = re.findall(pattern, resp.text, re.IGNORECASE)
            for ip, port, https in matches:
                protocol = "https" if https.lower() == "yes" else "http"
                yield f"{ip}:{port}", protocol
            logger.info(f"[free-proxy-list] Fetched {len(matches)} proxies")
        except Exception as e:
            logger.error(f"[free-proxy-list] Error: {e}")

    @staticmethod
    def fetch_from_proxy_list_download() -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from proxy-list.download"""
        for proto in ["http", "https"]:
            try:
                url = f"https://www.proxy-list.download/api/v1/get?type={proto}"
                resp = requests.get(url, headers=ProxyFetcher.HEADERS, timeout=15)
                proxies = resp.text.strip().split("\r\n")
                count = 0
                for proxy in proxies:
                    proxy = proxy.strip()
                    if re.match(r'\d+\.\d+\.\d+\.\d+:\d+', proxy):
                        yield proxy, proto
                        count += 1
                logger.info(f"[proxy-list-download] Fetched {count} {proto} proxies")
            except Exception as e:
                logger.error(f"[proxy-list-download] Error ({proto}): {e}")

    @staticmethod
    def fetch_from_geonode() -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from geonode.com"""
        try:
            url = "https://proxylist.geonode.com/api/proxy-list?limit=200&page=1&sort_by=lastChecked&sort_type=desc"
            resp = requests.get(url, headers=ProxyFetcher.HEADERS, timeout=15)
            data = resp.json()
            count = 0
            for item in data.get("data", []):
                ip = item.get("ip", "")
                port = item.get("port", "")
                protocols = item.get("protocols", ["http"])
                if ip and port:
                    yield f"{ip}:{port}", protocols[0] if protocols else "http"
                    count += 1
            logger.info(f"[geonode] Fetched {count} proxies")
        except Exception as e:
            logger.error(f"[geonode] Error: {e}")

    @staticmethod
    def fetch_from_proxyscrape() -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from proxyscrape.com"""
        for proto in ["http", "https", "socks4", "socks5"]:
            try:
                url = f"https://api.proxyscrape.com/v2/?request=displayproxies&protocol={proto}&timeout=10000&country=all&ssl=all&anonymity=all"
                resp = requests.get(url, headers=ProxyFetcher.HEADERS, timeout=15)
                proxies = resp.text.strip().split("\n")
                count = 0
                for proxy in proxies:
                    proxy = proxy.strip()
                    if re.match(r'\d+\.\d+\.\d+\.\d+:\d+', proxy):
                        yield proxy, proto
                        count += 1
                logger.info(f"[proxyscrape] Fetched {count} {proto} proxies")
            except Exception as e:
                logger.error(f"[proxyscrape] Error ({proto}): {e}")

    @staticmethod
    def fetch_from_spys() -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from spys.me"""
        try:
            url = "https://spys.me/proxy.txt"
            resp = requests.get(url, headers=ProxyFetcher.HEADERS, timeout=15)
            lines = resp.text.strip().split("\n")
            count = 0
            for line in lines:
                match = re.match(r'(\d+\.\d+\.\d+\.\d+:\d+)\s', line)
                if match:
                    proxy = match.group(1)
                    protocol = "https" if "S" in line else "http"
                    yield proxy, protocol
                    count += 1
            logger.info(f"[spys.me] Fetched {count} proxies")
        except Exception as e:
            logger.error(f"[spys.me] Error: {e}")

    @classmethod
    def fetch_all(cls) -> Generator[tuple[str, str], None, None]:
        """Fetch proxies from all sources"""
        fetchers = [
            cls.fetch_from_free_proxy_list,
            cls.fetch_from_proxy_list_download,
            cls.fetch_from_geonode,
            cls.fetch_from_proxyscrape,
            cls.fetch_from_spys,
        ]
        for fetcher in fetchers:
            try:
                logger.info(f"Running {fetcher.__name__}...")
                yield from fetcher()
            except Exception as e:
                logger.error(f"Error in {fetcher.__name__}: {e}")
                continue
