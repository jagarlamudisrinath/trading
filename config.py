"""Configuration settings for CoinGecko OHLC data fetcher"""

# API Configuration
BASE_URL = "https://api.coingecko.com/api/v3"
COINS_MARKETS_ENDPOINT = "/coins/markets"
OHLC_ENDPOINT = "/coins/{coin_id}/ohlc"

# Rate Limiting
CALLS_PER_MINUTE = 10
REQUEST_DELAY_SECONDS = 10

# Default Parameters
TOP_N_COINS = 5
VS_CURRENCY = "usd"
OHLC_DAYS = 365

# Retry Configuration
MAX_RETRIES = 3
BACKOFF_FACTOR = 2
REQUEST_TIMEOUT = 10

# Output Configuration
OUTPUT_DIR = "data"
CSV_DATE_FORMAT = "%Y%m%d"
DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S"
