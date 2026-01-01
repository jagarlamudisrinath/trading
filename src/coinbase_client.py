"""Coinbase API client for fetching OHLC data with daily candles"""

import requests
import time
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from ratelimit import limits, sleep_and_retry
import logging

logger = logging.getLogger(__name__)


class CoinbaseAPIError(Exception):
    """Custom exception for Coinbase API errors"""
    pass


class CoinbaseClient:
    """Client for interacting with Coinbase API"""

    def __init__(self):
        self.base_url = "https://api.exchange.coinbase.com"
        self.session = requests.Session()
        self.session.headers.update({
            'Accept': 'application/json',
            'User-Agent': 'Coinbase-OHLC-Fetcher/1.0'
        })

        # Coinbase product mapping (CoinGecko ID to Coinbase product ID)
        self.product_map = {
            'bitcoin': 'BTC-USD',
            'ethereum': 'ETH-USD',
            'tether': 'USDT-USD',
            'binancecoin': 'BNB-USD',
            'solana': 'SOL-USD',
            'ripple': 'XRP-USD',
            'usd-coin': 'USDC-USD',
            'cardano': 'ADA-USD',
            'dogecoin': 'DOGE-USD',
            'tron': 'TRX-USD',
            'avalanche-2': 'AVAX-USD',
            'chainlink': 'LINK-USD',
            'polkadot': 'DOT-USD',
            'polygon': 'MATIC-USD',
            'litecoin': 'LTC-USD',
            'shiba-inu': 'SHIB-USD',
            'bitcoin-cash': 'BCH-USD',
            'uniswap': 'UNI-USD',
            'stellar': 'XLM-USD',
            'cosmos': 'ATOM-USD',
            'monero': 'XMR-USD',
            'ethereum-classic': 'ETC-USD',
            'filecoin': 'FIL-USD',
            'aptos': 'APT-USD',
            'near': 'NEAR-USD',
        }

    @sleep_and_retry
    @limits(calls=10, period=1)  # Coinbase public API: 10 requests/second
    def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> any:
        """
        Make HTTP request to Coinbase API with rate limiting

        Args:
            endpoint: API endpoint path
            params: Query parameters

        Returns:
            JSON response

        Raises:
            CoinbaseAPIError: If API request fails
        """
        url = f"{self.base_url}{endpoint}"

        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.HTTPError as e:
            logger.error(f"HTTP error for {endpoint}: {e}")
            if response.status_code == 404:
                raise CoinbaseAPIError(f"Product not found: {endpoint}")
            raise CoinbaseAPIError(f"API request failed: {e}")
        except requests.exceptions.Timeout as e:
            logger.error(f"Timeout error for {endpoint}: {e}")
            raise CoinbaseAPIError(f"Request timeout: {e}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Request error for {endpoint}: {e}")
            raise CoinbaseAPIError(f"Request failed: {e}")
        except ValueError as e:
            logger.error(f"JSON decode error for {endpoint}: {e}")
            raise CoinbaseAPIError(f"Invalid JSON response: {e}")

    def get_coinbase_product(self, coin_id: str) -> Optional[str]:
        """
        Convert CoinGecko coin ID to Coinbase product ID

        Args:
            coin_id: CoinGecko coin ID (e.g., 'bitcoin')

        Returns:
            Coinbase product ID (e.g., 'BTC-USD') or None if not found
        """
        return self.product_map.get(coin_id.lower())

    def get_daily_candles(self, product_id: str, start_date: str, end_date: str) -> List[List]:
        """
        Fetch daily OHLC candles data from Coinbase

        Args:
            product_id: Coinbase product ID (e.g., 'BTC-USD')
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of candle arrays: [timestamp, low, high, open, close, volume]
        """
        logger.info(f"Fetching daily candles for {product_id}...")

        # Convert dates to ISO 8601 format
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1)

        start_iso = start_dt.isoformat()
        end_iso = end_dt.isoformat()

        endpoint = f"/products/{product_id}/candles"

        # Coinbase API parameters
        # Granularity: 86400 = 1 day in seconds
        # Max 300 candles per request
        params = {
            'start': start_iso,
            'end': end_iso,
            'granularity': 86400  # Daily candles (1 day = 86400 seconds)
        }

        all_candles = []

        try:
            # Coinbase returns max 300 candles per request
            # For date ranges > 300 days, we need to paginate
            current_start = start_dt

            while current_start < datetime.strptime(end_date, '%Y-%m-%d'):
                # Request 300 days at a time
                current_end = min(
                    current_start + timedelta(days=299),
                    datetime.strptime(end_date, '%Y-%m-%d')
                )

                params['start'] = current_start.isoformat()
                params['end'] = (current_end + timedelta(days=1)).isoformat()

                data = self._make_request(endpoint, params)

                if not isinstance(data, list):
                    raise CoinbaseAPIError(f"Expected list response from candles endpoint for {product_id}")

                if len(data) > 0:
                    all_candles.extend(data)
                    logger.info(f"Fetched {len(data)} candles for {product_id} ({current_start.date()} to {current_end.date()})")

                current_start = current_end + timedelta(days=1)

                # Rate limiting between pagination requests
                if current_start < datetime.strptime(end_date, '%Y-%m-%d'):
                    time.sleep(0.2)

            if len(all_candles) == 0:
                logger.warning(f"No candles data available for {product_id}")
            else:
                logger.info(f"Successfully fetched {len(all_candles)} total daily candles for {product_id}")

            return all_candles

        except Exception as e:
            logger.error(f"Failed to fetch candles for {product_id}: {e}")
            raise

    def get_ohlc_data(self, coin_id: str, start_date: str, end_date: str) -> List[List]:
        """
        Fetch OHLC data for a coin using CoinGecko ID

        Args:
            coin_id: CoinGecko coin ID (e.g., 'bitcoin')
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            List of OHLC arrays in CoinGecko format: [timestamp_ms, open, high, low, close]
        """
        coinbase_product = self.get_coinbase_product(coin_id)

        if not coinbase_product:
            raise CoinbaseAPIError(f"No Coinbase product mapping found for {coin_id}")

        logger.info(f"Fetching OHLC for {coin_id} ({coinbase_product})...")

        # Get candles from Coinbase
        candles = self.get_daily_candles(coinbase_product, start_date, end_date)

        # Convert Coinbase candles format to CoinGecko-compatible format
        # Coinbase: [timestamp, low, high, open, close, volume]
        # CoinGecko: [timestamp_ms, open, high, low, close]
        ohlc_data = []
        for candle in candles:
            ohlc_data.append([
                int(candle[0]) * 1000,  # timestamp (convert seconds to ms)
                float(candle[3]),        # open
                float(candle[2]),        # high
                float(candle[1]),        # low
                float(candle[4])         # close
            ])

        # Sort by timestamp (ascending)
        ohlc_data.sort(key=lambda x: x[0])

        return ohlc_data

    def test_connection(self) -> bool:
        """
        Test Coinbase API connectivity

        Returns:
            True if connection successful, False otherwise
        """
        try:
            endpoint = "/products/BTC-USD/ticker"
            response = self._make_request(endpoint)
            if response and 'price' in response:
                logger.info(f"Coinbase API connection test successful")
                logger.info(f"BTC-USD current price: ${float(response['price']):,.2f}")
                return True
            return False
        except Exception as e:
            logger.error(f"Coinbase API connection test failed: {e}")
            return False

    def get_server_time(self) -> Dict:
        """
        Get Coinbase server time

        Returns:
            Dictionary with server time
        """
        endpoint = "/time"
        return self._make_request(endpoint)

    def get_available_products(self) -> List[Dict]:
        """
        Get list of all available trading products

        Returns:
            List of product dictionaries
        """
        endpoint = "/products"
        return self._make_request(endpoint)

    def close(self):
        """Close the session"""
        self.session.close()
