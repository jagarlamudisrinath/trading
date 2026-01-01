#!/usr/bin/env python3
"""
DCA with Take-Profit Analysis Tool - PostgreSQL Edition
Analyzes Dollar Cost Averaging with profit-taking exit strategies
Reads data directly from PostgreSQL database
"""

import pandas as pd
import sys
import argparse
from datetime import datetime

import dca_config
from src.database.db_connection import DatabaseConnection
from src.database.db_operations import CryptoDatabase
from src.analysis.dca_calculator import DCASimulation
from src.analysis.take_profit_calculator import TakeProfitDCA
from src.analysis.metrics import calculate_take_profit_metrics


def load_data_from_db(db: CryptoDatabase, start_date: str, end_date: str) -> pd.DataFrame:
    """
    Load OHLC data from PostgreSQL database

    Args:
        db: CryptoDatabase instance
        start_date: Start date (YYYY-MM-DD)
        end_date: End date (YYYY-MM-DD)

    Returns:
        DataFrame with OHLC data for all coins
    """
    try:
        df = db.get_all_coins_data(start_date, end_date)
        if df.empty:
            print(f"ERROR: No data found in database for {start_date} to {end_date}")
            sys.exit(1)

        print(f"Loaded {len(df)} rows from database")
        print(f"Date range: {start_date} to {end_date}")
        print(f"Coins: {df['coin_id'].nunique()}\n")
        return df

    except Exception as e:
        print(f"ERROR: Failed to load data from database: {e}")
        sys.exit(1)


def analyze_coin_with_take_profit(coin_data: pd.DataFrame, symbol: str, coin_name: str,
                                   start_date: str, end_date: str):
    """Run take-profit analysis for a single coin"""
    print(f"="*70)
    print(f"{coin_name} ({symbol}) - TAKE-PROFIT ANALYSIS")
    print(f"="*70)

    # Base DCA (buy and hold)
    base_dca = DCASimulation(coin_data, dca_config.DEFAULT_INVESTMENT_AMOUNT)
    base_dca.simulate_purchases()
    base_results = base_dca.get_results()

    print(f"\nBase DCA (Buy & Hold):")
    print(f"  Total Invested:  ${base_results['total_invested']:,.2f}")
    print(f"  Final Value:     ${base_results['current_value']:,.2f}")
    print(f"  Profit/Loss:     ${base_results['profit_loss']:,.2f}")
    print(f"  ROI:             {base_results['roi_percent']:.2f}%")

    print(f"\nTake-Profit Strategies:\n")

    # Test each profit target
    for target in dca_config.PROFIT_TARGETS:
        tp_sim = TakeProfitDCA(coin_data, profit_target_pct=target,
                              investment_amount=dca_config.DEFAULT_INVESTMENT_AMOUNT)
        tp_sim.simulate_purchases()
        tp_results = tp_sim.get_results()

        comparison = calculate_take_profit_metrics(tp_results, base_results)

        print(f"  {target}% Target:")

        if tp_results['target_hit']:
            sale = tp_results['sale_event']
            print(f"    Status:      ✓ HIT")
            print(f"    Sell Date:   {sale['date']}")
            print(f"    Sell Price:  ${sale['price']:,.2f}")
            print(f"    Coins Sold:  {sale['coins_sold']:.8f}")
            print(f"    Proceeds:    ${sale['proceeds']:,.2f}")
            print(f"    Profit:      ${sale['profit']:+,.2f} ({sale['roi']:+.2f}%)")

            vs_base_diff = tp_results['current_value'] - base_results['current_value']
            vs_base_symbol = "BETTER" if vs_base_diff > 0 else "WORSE"

            if tp_results['opportunity_cost'] < 0:
                print(f"    vs Buy-Hold: ${abs(vs_base_diff):,.2f} {vs_base_symbol} (avoided losses!)")
            else:
                print(f"    vs Buy-Hold: ${abs(vs_base_diff):,.2f} {vs_base_symbol}")

            if tp_results['opportunity_cost'] != 0:
                opp_label = "missed gains" if tp_results['opportunity_cost'] > 0 else "avoided losses"
                print(f"    Opportunity: ${abs(tp_results['opportunity_cost']):,.2f} {opp_label}")
        else:
            print(f"    Status:      ✗ NOT HIT")
            print(f"    Final Value: ${tp_results['current_value']:,.2f} (same as buy-hold)")
            print(f"    ROI:         {tp_results['roi_percent']:.2f}%")

        print()

    # Recommendation
    best_strategy = "Buy-Hold"
    best_value = base_results['current_value']

    for target in dca_config.PROFIT_TARGETS:
        tp_sim = TakeProfitDCA(coin_data, profit_target_pct=target)
        tp_sim.simulate_purchases()
        tp_results = tp_sim.get_results()

        if tp_results['current_value'] > best_value:
            best_value = tp_results['current_value']
            best_strategy = f"{target}% Target"

    print(f"Recommendation: {best_strategy} provided best outcome\n")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description='DCA Take-Profit Analysis using PostgreSQL data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze all coins in database for December 2024
  python3 dca_tp_analysis_db.py --start 2024-12-01 --end 2024-12-31

  # Analyze specific coin
  python3 dca_tp_analysis_db.py --start 2024-12-01 --end 2024-12-31 --coin bitcoin

  # Show available data in database
  python3 dca_tp_analysis_db.py --show-data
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
        '--coin',
        type=str,
        help='Analyze specific coin only (e.g., bitcoin)'
    )
    parser.add_argument(
        '--show-data',
        action='store_true',
        help='Show available data in database and exit'
    )

    args = parser.parse_args()

    print("\n" + "="*70)
    print(" "*10 + "CRYPTOCURRENCY DCA + TAKE-PROFIT ANALYSIS")
    print(" "*15 + "(PostgreSQL Database Edition)")
    print("="*70 + "\n")

    # Connect to database
    print("Connecting to PostgreSQL database...")
    db_conn = DatabaseConnection()
    db = CryptoDatabase(db_conn)

    # Show data mode
    if args.show_data:
        print("\nAVAILABLE DATA IN DATABASE:")
        print("="*70)
        coverage = db.get_data_coverage()
        if coverage.empty:
            print("No data in database yet.")
            print("\nTip: Run fetch_to_db_coinbase.py to fetch data first")
        else:
            print(coverage.to_string(index=False))
        print()
        db_conn.close_all()
        return 0

    # Validate date arguments
    if not args.start or not args.end:
        print("ERROR: --start and --end dates are required")
        print("Use --help for more information")
        print("\nTip: Use --show-data to see what data is available in the database")
        db_conn.close_all()
        return 1

    # Update DCA config with provided dates
    dca_config.START_DATE = args.start
    dca_config.END_DATE = args.end

    # Load data from database
    df = load_data_from_db(db, args.start, args.end)

    # Get available coins
    available_coins = df['coin_id'].unique()

    # Filter to specific coin if requested
    if args.coin:
        if args.coin not in available_coins:
            print(f"ERROR: Coin '{args.coin}' not found in database")
            print(f"Available coins: {', '.join(available_coins)}")
            db_conn.close_all()
            return 1
        available_coins = [args.coin]
        df = df[df['coin_id'] == args.coin]

    # Run analysis for each coin
    for coin_id in available_coins:
        coin_data = df[df['coin_id'] == coin_id].copy()
        symbol = coin_data.iloc[0]['symbol']
        coin_name = coin_data.iloc[0]['name']

        analyze_coin_with_take_profit(coin_data, symbol, coin_name, args.start, args.end)

    print("="*70)
    print("Analysis complete!")
    print("="*70 + "\n")

    db_conn.close_all()
    return 0


if __name__ == "__main__":
    sys.exit(main())
