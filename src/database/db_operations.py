"""Database operations for crypto OHLC data"""

from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import pandas as pd
import psycopg2
from psycopg2 import sql


class CryptoDatabase:
    """Database operations for crypto OHLC data"""

    def __init__(self, db_conn):
        """
        Initialize database operations

        Args:
            db_conn: DatabaseConnection instance
        """
        self.db = db_conn

    def insert_or_update_coin(self, coin_id: str, symbol: str, name: str, market_cap_rank: int = None):
        """
        Insert or update coin metadata

        Args:
            coin_id: CoinGecko coin ID
            symbol: Coin symbol (e.g., BTC)
            name: Coin name (e.g., Bitcoin)
            market_cap_rank: Market cap ranking
        """
        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO top_coins (coin_id, symbol, name, market_cap_rank, last_updated)
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (coin_id) DO UPDATE
                SET symbol = EXCLUDED.symbol,
                    name = EXCLUDED.name,
                    market_cap_rank = EXCLUDED.market_cap_rank,
                    last_updated = CURRENT_TIMESTAMP
            """, (coin_id, symbol, name, market_cap_rank))
            conn.commit()
            cursor.close()
        except Exception as e:
            conn.rollback()
            print(f"✗ Error inserting/updating coin {coin_id}: {e}")
            raise
        finally:
            self.db.return_connection(conn)

    def get_existing_date_range(self, coin_id: str) -> Optional[Tuple[datetime, datetime]]:
        """
        Check what date range already exists for a coin

        Args:
            coin_id: CoinGecko coin ID

        Returns:
            (min_date, max_date) tuple or None if no data exists
        """
        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT MIN(datetime), MAX(datetime)
                FROM ohlc_data
                WHERE coin_id = %s
            """, (coin_id,))
            result = cursor.fetchone()
            cursor.close()

            if result[0] and result[1]:
                return (result[0], result[1])
            return None
        finally:
            self.db.return_connection(conn)

    def check_data_exists(self, coin_id: str, start_date: str, end_date: str) -> Dict:
        """
        Check if data exists for given date range and identify missing gaps

        Args:
            coin_id: CoinGecko coin ID
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            Dictionary with:
                - exists: bool (True if any data found)
                - existing_count: int (number of records)
                - missing_ranges: List[(start, end)] (date gaps to fetch)
                - min_date: datetime (earliest record)
                - max_date: datetime (latest record)
        """
        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*), MIN(datetime), MAX(datetime)
                FROM ohlc_data
                WHERE coin_id = %s
                  AND datetime >= %s
                  AND datetime <= %s
            """, (coin_id, start_date, end_date))

            count, min_dt, max_dt = cursor.fetchone()
            cursor.close()

            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            end_dt = datetime.strptime(end_date, '%Y-%m-%d')

            missing_ranges = []

            if count == 0:
                # No data at all - need entire range
                missing_ranges = [(start_date, end_date)]
            else:
                # Check for gaps at the beginning and end
                if min_dt > start_dt:
                    # Missing data at the beginning
                    gap_end = (min_dt - timedelta(days=1)).strftime('%Y-%m-%d')
                    missing_ranges.append((start_date, gap_end))

                if max_dt < end_dt:
                    # Missing data at the end
                    gap_start = (max_dt + timedelta(days=1)).strftime('%Y-%m-%d')
                    missing_ranges.append((gap_start, end_date))

            return {
                'exists': count > 0,
                'existing_count': count,
                'missing_ranges': missing_ranges,
                'min_date': min_dt,
                'max_date': max_dt
            }
        finally:
            self.db.return_connection(conn)

    def insert_ohlc_data(self, coin_id: str, ohlc_df: pd.DataFrame) -> int:
        """
        Insert OHLC data into database (upsert to handle duplicates)

        Args:
            coin_id: CoinGecko coin ID
            ohlc_df: DataFrame with columns: timestamp, datetime, open, high, low, close

        Returns:
            Number of records inserted/updated
        """
        if ohlc_df.empty:
            return 0

        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()

            insert_query = """
                INSERT INTO ohlc_data (coin_id, timestamp, datetime, open, high, low, close)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (coin_id, timestamp) DO UPDATE
                SET open = EXCLUDED.open,
                    high = EXCLUDED.high,
                    low = EXCLUDED.low,
                    close = EXCLUDED.close
            """

            records = []
            for _, row in ohlc_df.iterrows():
                records.append((
                    coin_id,
                    int(row['timestamp']),
                    row['datetime'],
                    float(row['open']),
                    float(row['high']),
                    float(row['low']),
                    float(row['close'])
                ))

            cursor.executemany(insert_query, records)
            conn.commit()
            count = cursor.rowcount
            cursor.close()

            return count
        except Exception as e:
            conn.rollback()
            print(f"✗ Error inserting OHLC data for {coin_id}: {e}")
            raise
        finally:
            self.db.return_connection(conn)

    def get_ohlc_data(self, coin_id: str, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Retrieve OHLC data from database for date range

        Args:
            coin_id: CoinGecko coin ID
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            DataFrame with OHLC data sorted by timestamp
        """
        conn = self.db.get_connection()
        try:
            query = """
                SELECT coin_id, timestamp, datetime, open, high, low, close
                FROM ohlc_data
                WHERE coin_id = %s
                  AND datetime >= %s
                  AND datetime <= %s
                ORDER BY timestamp
            """

            df = pd.read_sql_query(query, conn, params=(coin_id, start_date, end_date))
            return df
        except Exception as e:
            print(f"✗ Error retrieving OHLC data for {coin_id}: {e}")
            raise
        finally:
            self.db.return_connection(conn)

    def get_all_coins_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Retrieve OHLC data for all coins in date range

        Args:
            start_date: Start date (YYYY-MM-DD)
            end_date: End date (YYYY-MM-DD)

        Returns:
            DataFrame with OHLC data for all coins
        """
        conn = self.db.get_connection()
        try:
            query = """
                SELECT
                    o.coin_id,
                    c.symbol,
                    c.name,
                    o.timestamp,
                    o.datetime,
                    o.open,
                    o.high,
                    o.low,
                    o.close
                FROM ohlc_data o
                JOIN top_coins c ON o.coin_id = c.coin_id
                WHERE o.datetime >= %s
                  AND o.datetime <= %s
                ORDER BY c.market_cap_rank, o.timestamp
            """

            df = pd.read_sql_query(query, conn, params=(start_date, end_date))
            return df
        except Exception as e:
            print(f"✗ Error retrieving all coins data: {e}")
            raise
        finally:
            self.db.return_connection(conn)

    def log_fetch(self, coin_id: str, start_date: str, end_date: str,
                  records_fetched: int, api_calls: int):
        """
        Log API fetch activity

        Args:
            coin_id: CoinGecko coin ID
            start_date: Start date of fetch (YYYY-MM-DD)
            end_date: End date of fetch (YYYY-MM-DD)
            records_fetched: Number of records fetched
            api_calls: Number of API calls made
        """
        conn = self.db.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO fetch_log (coin_id, start_date, end_date, records_fetched, api_calls_made)
                VALUES (%s, %s, %s, %s, %s)
            """, (coin_id, start_date, end_date, records_fetched, api_calls))
            conn.commit()
            cursor.close()
        except Exception as e:
            conn.rollback()
            print(f"✗ Error logging fetch for {coin_id}: {e}")
        finally:
            self.db.return_connection(conn)

    def get_data_coverage(self) -> pd.DataFrame:
        """
        Get data coverage summary for all coins

        Returns:
            DataFrame with coverage stats per coin
        """
        conn = self.db.get_connection()
        try:
            query = "SELECT * FROM data_coverage ORDER BY market_cap_rank"
            df = pd.read_sql_query(query, conn)
            return df
        except Exception as e:
            print(f"✗ Error getting data coverage: {e}")
            raise
        finally:
            self.db.return_connection(conn)

    def get_fetch_history(self, coin_id: Optional[str] = None, limit: int = 20) -> pd.DataFrame:
        """
        Get fetch history log

        Args:
            coin_id: Optional coin ID to filter by
            limit: Maximum number of records to return

        Returns:
            DataFrame with fetch history
        """
        conn = self.db.get_connection()
        try:
            if coin_id:
                query = """
                    SELECT * FROM fetch_log
                    WHERE coin_id = %s
                    ORDER BY fetch_timestamp DESC
                    LIMIT %s
                """
                df = pd.read_sql_query(query, conn, params=(coin_id, limit))
            else:
                query = """
                    SELECT * FROM fetch_log
                    ORDER BY fetch_timestamp DESC
                    LIMIT %s
                """
                df = pd.read_sql_query(query, conn, params=(limit,))
            return df
        except Exception as e:
            print(f"✗ Error getting fetch history: {e}")
            raise
        finally:
            self.db.return_connection(conn)
