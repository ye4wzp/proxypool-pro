"""
Configuration module for ProxyPool Pro
"""

import os

# API Configuration
API_HOST = os.getenv("PROXY_POOL_HOST", "0.0.0.0")
API_PORT = int(os.getenv("PROXY_POOL_PORT", "5010"))

# Database
DB_PATH = os.getenv("PROXY_POOL_DB", "proxies.db")

# Scheduler intervals (seconds)
FETCH_INTERVAL = int(os.getenv("FETCH_INTERVAL", "300"))      # 5 minutes
VALIDATE_INTERVAL = int(os.getenv("VALIDATE_INTERVAL", "600"))  # 10 minutes

# Validation
VALIDATE_URL = os.getenv("VALIDATE_URL", "https://httpbin.org/ip")
VALIDATE_TIMEOUT = int(os.getenv("VALIDATE_TIMEOUT", "10"))
MAX_CONCURRENT_VALIDATIONS = int(os.getenv("MAX_CONCURRENT", "50"))

# Proxy quality thresholds
MIN_SCORE = 0  # Minimum score to keep a proxy
MAX_SCORE = 100  # Maximum score
INITIAL_SCORE = 50  # Starting score for new proxies
SCORE_INCREMENT = 10  # Score added on successful validation
SCORE_DECREMENT = 20  # Score subtracted on failed validation

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
