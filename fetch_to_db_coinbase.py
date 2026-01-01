#!/usr/bin/env python3
"""
Fetch cryptocurrency data to PostgreSQL database using Coinbase API
Gets daily candles (true 1d interval) and avoids duplicate API calls
"""

import argparse
import sys
from datetime import datetime

from src.database.db_connection import DatabaseConnection
from src.database.db_operations import CryptoDatabase
from src.coinbase_client import CoinbaseClient
from src.data_fetcher_smart import SmartDataFetcher


def validate_date(date_string: str) -> str:
    """
    Validate date format

    Args:
        date_string: Date string to validate

    Returns:
        Validated date string

    Raises:
        ValueError: If date format is invalid
    """
    try:
        datetime.strptime(date_string, '%Y-%m-%d')
        return date_string
    except ValueError:
        raise ValueError(f"Invalid date format: {date_string}. Use YYYY-MM-DD")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='Fetch crypto OHLC data to PostgreSQL using Coinbase API (Daily Candles)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Backfill bitcoin with 5 years of data (default)
  python3 fetch_to_db_coinbase.py --coin-id bitcoin

  # Fetch ethereum for specific date range
  python3 fetch_to_db_coinbase.py --coin-id ethereum --start 2024-01-01 --end 2024-12-31

  # Backfill solana (automatically chunks into 30-day requests)
  python3 fetch_to_db_coinbase.py --coin-id solana

  # Update dogecoin with latest data
  python3 fetch_to_db_coinbase.py --coin-id dogecoin --start 2025-11-01 --end 2025-12-30

  # Show available coins (pass invalid coin_id)
  python3 fetch_to_db_coinbase.py --coin-id invalid

  # Show data coverage summary
  python3 fetch_to_db_coinbase.py --summary

  # Show fetch history
  python3 fetch_to_db_coinbase.py --history

  # Test Coinbase API connection
  python3 fetch_to_db_coinbase.py --test-coinbase
        """
    )

    parser.add_argument(
        '--start',
        type=str,
        help='Start date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--end',
        type=str,
        help='End date (YYYY-MM-DD)'
    )
    parser.add_argument(
        '--coin-id',
        type=str,
        help='Coin ID (e.g., bitcoin, ethereum, solana)'
    )
    parser.add_argument(
        '--summary',
        action='store_true',
        help='Show data coverage summary and exit'
    )
    parser.add_argument(
        '--history',
        action='store_true',
        help='Show fetch history and exit'
    )
    parser.add_argument(
        '--test-connection',
        action='store_true',
        help='Test database connection and exit'
    )
    parser.add_argument(
        '--test-coinbase',
        action='store_true',
        help='Test Coinbase API connection and exit'
    )

    args = parser.parse_args()

    # Connect to database
    print("\n" + "="*70)
    print("CRYPTO DATA FETCHER - Coinbase API Edition (Daily Candles)")
    print("="*70)

    try:
        print("\nConnecting to PostgreSQL database...")
        db_conn = DatabaseConnection()

        if args.test_connection:
            db_conn.test_connection()
            db_conn.close_all()
            return 0

        # Test Coinbase API
        if args.test_coinbase:
            print("\nTesting Coinbase API connection...")
            coinbase = CoinbaseClient()
            if coinbase.test_connection():
                server_time = coinbase.get_server_time()
                print(f"✓ Coinbase API connection successful")
                print(f"  Server time: {server_time.get('iso', 'N/A')}")
            else:
                print("✗ Coinbase API connection failed")
            coinbase.close()
            db_conn.close_all()
            return 0

        db = CryptoDatabase(db_conn)

        # Summary mode
        if args.summary:
            print("\nDATA COVERAGE SUMMARY:")
            print("="*70)
            coverage = db.get_data_coverage()
            if coverage.empty:
                print("No data in database yet.")
            else:
                print(coverage.to_string(index=False))
            print()
            db_conn.close_all()
            return 0

        # History mode
        if args.history:
            print("\nFETCH HISTORY (Last 20 fetches):")
            print("="*70)
            history = db.get_fetch_history(limit=20)
            if history.empty:
                print("No fetch history yet.")
            else:
                print(history.to_string(index=False))
            print()
            db_conn.close_all()
            return 0

        # Validate required arguments for fetching
        if not args.coin_id:
            print("\nError: --coin-id is required for fetching data")
            print("Use --help for more information")
            print("\nTip: Use --summary to see what data is already in the database")
            print("     Use --history to see recent fetch operations")
            print("     Use --test-coinbase to test Coinbase API connection")
            db_conn.close_all()
            return 1

        # Initialize Coinbase client early to validate coin_id
        coinbase = CoinbaseClient()

        # Validate coin_id is available on Coinbase
        if args.coin_id not in coinbase.product_map:
            print(f"\nError: '{args.coin_id}' not available on Coinbase")
            print("\nAvailable coins:")
            for cid in sorted(coinbase.product_map.keys()):
                print(f"  {cid:20s} → {coinbase.product_map[cid]}")
            db_conn.close_all()
            return 1

        # Calculate default dates if not provided
        if not args.start or not args.end:
            from datetime import timedelta
            today = datetime.now()
            yesterday = today - timedelta(days=1)
            five_years_ago = yesterday - timedelta(days=5*365)

            start_date = five_years_ago.strftime('%Y-%m-%d')
            end_date = yesterday.strftime('%Y-%m-%d')

            print(f"\nUsing default 5-year backfill:")
            print(f"  Start: {start_date}")
            print(f"  End: {end_date}")
        else:
            # Validate user-provided dates
            try:
                start_date = validate_date(args.start)
                end_date = validate_date(args.end)
            except ValueError as e:
                print(f"\nError: {e}")
                db_conn.close_all()
                return 1

            # Check date order
            if datetime.strptime(start_date, '%Y-%m-%d') > datetime.strptime(end_date, '%Y-%m-%d'):
                print("\nError: Start date must be before end date")
                db_conn.close_all()
                return 1

        # Test Coinbase connectivity
        print("\nTesting Coinbase API...")
        if not coinbase.test_connection():
            print("✗ Failed to connect to Coinbase API")
            db_conn.close_all()
            return 1
        print("✓ Coinbase API ready")

        # Get coin metadata
        coin_id = args.coin_id
        coinbase_product = coinbase.get_coinbase_product(coin_id)

        # Create coin info dict
        coin_info = {
            'id': coin_id,
            'symbol': coinbase_product.split('-')[0],  # 'BTC' from 'BTC-USD'
            'name': coin_id.title(),  # 'bitcoin' → 'Bitcoin'
            'market_cap_rank': None
        }

        print(f"\n✓ Coin '{coin_id}' maps to Coinbase product: {coinbase_product}")

        # Smart fetcher using Coinbase API
        fetcher = SmartDataFetcher(db, coinbase)

        # Fetch data intelligently
        print(f"\n{'='*70}")
        print(f"FETCHING: {coin_info['name']} ({coin_info['symbol']})")
        print(f"Date range: {start_date} to {end_date}")
        print(f"{'='*70}")

        try:
            final_df = fetcher.fetch_ohlc_smart(
                coin_id=coin_id,
                symbol=coin_info['symbol'],
                name=coin_info['name'],
                start_date=start_date,
                end_date=end_date,
                market_cap_rank=None
            )
        except Exception as e:
            print(f"\n✗ Failed to fetch {coin_info['name']}: {e}")
            import traceback
            traceback.print_exc()
            db_conn.close_all()
            return 1

        # Show summary
        print("\n" + "="*70)
        print("FINAL SUMMARY")
        print("="*70)

        if not final_df.empty:
            print(f"✓ {coin_info['name']:20s} {len(final_df):5d} daily candles")
            print(f"  Date range: {final_df['datetime'].min()} to {final_df['datetime'].max()}")
        else:
            print(f"✗ No data retrieved for {coin_info['name']}")

        print("\nTip: Run with --summary to see complete data coverage")
        print("     Run with --history to see fetch operation log")

        # Close connections
        coinbase.close()
        db_conn.close_all()

        print("\n" + "="*70)
        print("Done!")
        print("="*70 + "\n")

        return 0

    except KeyboardInterrupt:
        print("\n\nInterrupted by user. Exiting...")
        return 1
    except Exception as e:
        print(f"\n✗ Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
