#!/usr/bin/env python3
"""
Export cryptocurrency data from PostgreSQL database to CSV
For use with DCA analysis scripts
"""

import argparse
import sys
from datetime import datetime

from src.database.db_connection import DatabaseConnection
from src.database.db_operations import CryptoDatabase


def main():
    """Export database data to CSV"""
    parser = argparse.ArgumentParser(
        description='Export crypto OHLC data from PostgreSQL to CSV',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Export all data in database
  python3 export_db_to_csv.py --output data/crypto_daily_candles.csv

  # Export specific date range
  python3 export_db_to_csv.py --start 2024-12-01 --end 2024-12-31 --output data/december_2024.csv

  # Export specific coins
  python3 export_db_to_csv.py --coins bitcoin,ethereum --output data/btc_eth.csv
        """
    )

    parser.add_argument(
        '--output',
        type=str,
        default='data/crypto_ohlc_export.csv',
        help='Output CSV file path (default: data/crypto_ohlc_export.csv)'
    )
    parser.add_argument(
        '--start',
        type=str,
        help='Start date (YYYY-MM-DD), optional'
    )
    parser.add_argument(
        '--end',
        type=str,
        help='End date (YYYY-MM-DD), optional'
    )
    parser.add_argument(
        '--coins',
        type=str,
        help='Comma-separated list of coin IDs (e.g., bitcoin,ethereum), optional'
    )

    args = parser.parse_args()

    print("\n" + "="*70)
    print("EXPORT DATABASE TO CSV")
    print("="*70)

    try:
        # Connect to database
        print("\nConnecting to PostgreSQL database...")
        db_conn = DatabaseConnection()
        db = CryptoDatabase(db_conn)

        # Build query parameters
        if args.start and args.end:
            print(f"\nDate range: {args.start} to {args.end}")
            df = db.get_all_coins_data(args.start, args.end)
        else:
            # Get all data
            print("\nExporting all data from database...")
            conn = db_conn.get_connection()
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
                ORDER BY c.market_cap_rank, o.timestamp
            """
            import pandas as pd
            df = pd.read_sql_query(query, conn)
            db_conn.return_connection(conn)

        if df.empty:
            print("✗ No data found in database")
            db_conn.close_all()
            return 1

        # Filter by coins if specified
        if args.coins:
            coin_list = [c.strip() for c in args.coins.split(',')]
            df = df[df['coin_id'].isin(coin_list)]
            print(f"Filtered to coins: {', '.join(coin_list)}")

        if df.empty:
            print("✗ No data found matching filters")
            db_conn.close_all()
            return 1

        # Show summary
        print("\n" + "="*70)
        print("DATA SUMMARY")
        print("="*70)
        print(f"Total records: {len(df)}")
        print(f"Coins: {df['coin_id'].nunique()}")
        print(f"Date range: {df['datetime'].min()} to {df['datetime'].max()}")
        print(f"\nRecords per coin:")
        for coin_id, count in df.groupby('coin_id').size().items():
            coin_name = df[df['coin_id'] == coin_id].iloc[0]['name']
            print(f"  {coin_name:15s} {count:5d} candles")

        # Export to CSV
        print(f"\nExporting to: {args.output}")
        df.to_csv(args.output, index=False)
        print(f"✓ Successfully exported {len(df)} records to CSV")

        # Verify file
        import os
        file_size = os.path.getsize(args.output)
        print(f"  File size: {file_size:,} bytes")

        db_conn.close_all()

        print("\n" + "="*70)
        print("Export complete!")
        print(f"\nYou can now use this CSV with DCA analysis:")
        print(f"  python3 dca_tp_analysis.py")
        print("="*70 + "\n")

        return 0

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
