"""Smart data fetcher that avoids duplicate API calls"""

import time
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import pandas as pd

from src.database.db_operations import CryptoDatabase
import config


class SmartDataFetcher:
    """Intelligent data fetcher that checks database before calling API"""

    def __init__(self, db: CryptoDatabase, api_client):
        """
        Initialize smart fetcher

        Args:
            db: CryptoDatabase instance
            api_client: API client instance (CoinbaseClient, etc.)
        """
        self.db = db
        self.api = api_client

    def _convert_ohlc_to_dataframe(self, ohlc_data: List[List], coin_id: str) -> pd.DataFrame:
        """
        Convert raw OHLC data to DataFrame

        Args:
            ohlc_data: List of [timestamp_ms, open, high, low, close]
            coin_id: CoinGecko coin ID

        Returns:
            DataFrame with processed OHLC data
        """
        if not ohlc_data:
            return pd.DataFrame()

        df = pd.DataFrame(ohlc_data, columns=['timestamp', 'open', 'high', 'low', 'close'])
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['coin_id'] = coin_id

        return df

    def _calculate_days_between(self, start_date: str, end_date: str) -> int:
        """
        Calculate number of days between two dates

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Number of days
        """
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        return (end - start).days

    def _split_into_chunks(self, start_date: str, end_date: str, chunk_days: int = 30) -> List[Tuple[str, str]]:
        """
        Split a date range into smaller chunks

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            chunk_days: Maximum days per chunk (default: 30)

        Returns:
            List of (chunk_start, chunk_end) tuples
        """
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')

        chunks = []
        current_start = start_dt

        while current_start <= end_dt:
            current_end = min(
                current_start + timedelta(days=chunk_days - 1),
                end_dt
            )

            chunks.append((
                current_start.strftime('%Y-%m-%d'),
                current_end.strftime('%Y-%m-%d')
            ))

            current_start = current_end + timedelta(days=1)

        return chunks

    def fetch_ohlc_smart(self, coin_id: str, symbol: str, name: str,
                        start_date: str, end_date: str, market_cap_rank: int = None) -> pd.DataFrame:
        """
        Fetch OHLC data intelligently:
        1. Check what data already exists in database
        2. Fetch only missing date ranges from API
        3. Store new data in database
        4. Return complete dataset

        Args:
            coin_id: CoinGecko coin ID
            symbol: Coin symbol (e.g., BTC)
            name: Coin name (e.g., Bitcoin)
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)
            market_cap_rank: Market cap ranking

        Returns:
            DataFrame with complete OHLC data for the date range
        """
        print(f"\n{'='*70}")
        print(f"Fetching {name} ({symbol}) - {coin_id}")
        print(f"Date range: {start_date} to {end_date}")
        print(f"{'='*70}")

        # Insert/update coin metadata
        self.db.insert_or_update_coin(coin_id, symbol, name, market_cap_rank)

        # Check existing data
        check_result = self.db.check_data_exists(coin_id, start_date, end_date)

        if check_result['existing_count'] > 0:
            print(f"✓ Found {check_result['existing_count']} existing records in database")
            print(f"  Date range: {check_result['min_date']} to {check_result['max_date']}")

        if not check_result['missing_ranges']:
            print(f"✓ All data already exists in database - No API calls needed!")
            return self.db.get_ohlc_data(coin_id, start_date, end_date)

        # Fetch missing data
        print(f"\n→ Need to fetch {len(check_result['missing_ranges'])} missing range(s) from API:")
        api_calls = 0
        total_new_records = 0

        for missing_start, missing_end in check_result['missing_ranges']:
            # Calculate days for this range
            days = self._calculate_days_between(missing_start, missing_end)
            print(f"\n  Gap detected: {missing_start} to {missing_end} ({days} days)")

            # Split into 30-day chunks if necessary
            if days > 30:
                chunks = self._split_into_chunks(missing_start, missing_end, chunk_days=30)
                print(f"    → Splitting into {len(chunks)} chunks of ≤30 days each")
            else:
                chunks = [(missing_start, missing_end)]

            # Fetch each chunk separately
            for chunk_idx, (chunk_start, chunk_end) in enumerate(chunks, 1):
                chunk_days = self._calculate_days_between(chunk_start, chunk_end)
                print(f"\n    Chunk {chunk_idx}/{len(chunks)}: {chunk_start} to {chunk_end} ({chunk_days} days)")

                try:
                    # Fetch from API (support CoinGecko, Binance, and Coinbase)
                    # Check API type by available methods
                    if hasattr(self.api, 'get_binance_symbol') or hasattr(self.api, 'get_coinbase_product'):
                        # Binance or Coinbase API - uses start_date and end_date
                        ohlc_data = self.api.get_ohlc_data(coin_id, chunk_start, chunk_end)
                    else:
                        # CoinGecko API - uses days parameter
                        ohlc_data = self.api.get_ohlc_data(coin_id, days=chunk_days)
                    api_calls += 1

                    # Convert to DataFrame
                    df = self._convert_ohlc_to_dataframe(ohlc_data, coin_id)

                    if df.empty:
                        print(f"      ✗ No data returned from API")
                        continue

                    # Filter to exact date range (API may return extra data)
                    df['date_only'] = df['datetime'].dt.date
                    chunk_start_date = datetime.strptime(chunk_start, '%Y-%m-%d').date()
                    chunk_end_date = datetime.strptime(chunk_end, '%Y-%m-%d').date()

                    df_filtered = df[
                        (df['date_only'] >= chunk_start_date) &
                        (df['date_only'] <= chunk_end_date)
                    ].copy()

                    df_filtered = df_filtered.drop('date_only', axis=1)

                    # Insert into database
                    inserted = self.db.insert_ohlc_data(coin_id, df_filtered)
                    total_new_records += inserted
                    print(f"      ✓ Inserted {inserted} new records into database")

                    # Respect rate limits (different for each API)
                    if hasattr(self.api, 'get_binance_symbol'):
                        delay = 0.1  # Binance: 1200/min, so 0.1s is safe
                    elif hasattr(self.api, 'get_coinbase_product'):
                        delay = 0.15  # Coinbase: 10/sec public, so 0.15s is safe
                    else:
                        delay = config.REQUEST_DELAY_SECONDS  # CoinGecko: slower rate limit

                    print(f"      Waiting {delay}s before next request...")
                    time.sleep(delay)

                except Exception as e:
                    print(f"      ✗ Error fetching chunk: {e}")
                    continue

        # Log the fetch
        if api_calls > 0:
            self.db.log_fetch(coin_id, start_date, end_date, total_new_records, api_calls)

        # Get complete dataset from database
        print(f"\n✓ Fetch complete!")
        print(f"  API calls made: {api_calls}")
        print(f"  New records added: {total_new_records}")

        final_df = self.db.get_ohlc_data(coin_id, start_date, end_date)
        print(f"  Total records in database for this range: {len(final_df)}")

        return final_df

    def fetch_multiple_coins(self, coins: List[Dict], start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """
        Fetch OHLC data for multiple coins intelligently

        Args:
            coins: List of coin dictionaries with 'id', 'symbol', 'name', 'market_cap_rank'
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Dictionary mapping coin_id to DataFrame
        """
        results = {}

        print(f"\n{'='*70}")
        print(f"SMART FETCHING: {len(coins)} coins from {start_date} to {end_date}")
        print(f"{'='*70}")

        for i, coin in enumerate(coins, 1):
            coin_id = coin['id']
            symbol = coin['symbol'].upper()
            name = coin['name']
            market_cap_rank = coin.get('market_cap_rank')

            print(f"\n[{i}/{len(coins)}] Processing {name}...")

            try:
                df = self.fetch_ohlc_smart(
                    coin_id=coin_id,
                    symbol=symbol,
                    name=name,
                    start_date=start_date,
                    end_date=end_date,
                    market_cap_rank=market_cap_rank
                )
                results[coin_id] = df

            except Exception as e:
                print(f"✗ Failed to fetch {name}: {e}")
                results[coin_id] = pd.DataFrame()

        print(f"\n{'='*70}")
        print(f"SUMMARY: Fetched data for {len([r for r in results.values() if not r.empty])}/{len(coins)} coins")
        print(f"{'='*70}\n")

        return results

    def get_data_summary(self) -> pd.DataFrame:
        """
        Get summary of all data in database

        Returns:
            DataFrame with coverage statistics
        """
        return self.db.get_data_coverage()

    def get_fetch_history(self, coin_id: str = None, limit: int = 20) -> pd.DataFrame:
        """
        Get recent fetch history

        Args:
            coin_id: Optional coin ID to filter
            limit: Number of records to return

        Returns:
            DataFrame with fetch history
        """
        return self.db.get_fetch_history(coin_id, limit)
