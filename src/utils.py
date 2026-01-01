"""Utility functions for data formatting, CSV operations, and logging"""

import os
import logging
from datetime import datetime
from typing import List, Dict
import pandas as pd

import config


def setup_logging(level=logging.INFO):
    """
    Configure logging with timestamps and proper formatting

    Args:
        level: Logging level (default: INFO)
    """
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )


def format_ohlc_dataframe(ohlc_data: List[List], coin_info: Dict) -> pd.DataFrame:
    """
    Convert OHLC API response to pandas DataFrame with proper formatting

    Args:
        ohlc_data: List of OHLC arrays [timestamp_ms, open, high, low, close]
        coin_info: Dictionary with coin metadata (id, symbol, name)

    Returns:
        DataFrame with columns: coin_id, symbol, name, timestamp, datetime, open, high, low, close
    """
    if not ohlc_data:
        return pd.DataFrame()

    df = pd.DataFrame(ohlc_data, columns=['timestamp', 'open', 'high', 'low', 'close'])

    df['coin_id'] = coin_info.get('id', 'unknown')
    df['symbol'] = coin_info.get('symbol', 'unknown').upper()
    df['name'] = coin_info.get('name', 'unknown')

    df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms').dt.strftime(config.DATETIME_FORMAT)

    column_order = ['coin_id', 'symbol', 'name', 'timestamp', 'datetime', 'open', 'high', 'low', 'close']
    df = df[column_order]

    df = df.sort_values('timestamp')

    return df


def save_to_csv(df: pd.DataFrame, filename: str, output_dir: str = config.OUTPUT_DIR) -> str:
    """
    Save DataFrame to CSV file

    Args:
        df: DataFrame to save
        filename: Name of the CSV file
        output_dir: Directory to save file (default: from config)

    Returns:
        Full path to saved CSV file
    """
    os.makedirs(output_dir, exist_ok=True)

    filepath = os.path.join(output_dir, filename)

    df.to_csv(filepath, index=False)

    return filepath


def generate_csv_filename(prefix: str = "crypto_ohlc") -> str:
    """
    Generate timestamped CSV filename

    Args:
        prefix: Filename prefix (default: crypto_ohlc)

    Returns:
        Filename in format: prefix_YYYYMMDD.csv
    """
    date_str = datetime.now().strftime(config.CSV_DATE_FORMAT)
    return f"{prefix}_{date_str}.csv"


def print_summary(total_coins: int, successful: int, failed: int, csv_path: str):
    """
    Print execution summary

    Args:
        total_coins: Total number of coins attempted
        successful: Number of successful fetches
        failed: Number of failed fetches
        csv_path: Path to output CSV file
    """
    print("\n" + "="*60)
    print("EXECUTION SUMMARY")
    print("="*60)
    print(f"Total coins attempted: {total_coins}")
    print(f"Successful fetches:    {successful}")
    print(f"Failed fetches:        {failed}")
    print(f"Success rate:          {(successful/total_coins*100):.1f}%")
    print(f"\nOutput saved to:       {csv_path}")
    print("="*60 + "\n")
