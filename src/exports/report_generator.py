"""Report generation and data export for DCA analysis"""

import os
import pandas as pd
from datetime import datetime
from typing import Dict, Any, List

import dca_config
from src.analysis.metrics import find_best_worst_entries


def generate_console_report(all_results: Dict[str, Dict], coin_names: Dict[str, str]) -> None:
    """
    Print formatted DCA analysis report to console

    Args:
        all_results: Dictionary with results for each coin
        coin_names: Dictionary mapping symbols to full names
    """
    print("\n" + "="*70)
    print(" "*20 + "DOLLAR COST AVERAGING ANALYSIS REPORT")
    print("="*70)
    print(f"Investment Strategy:")
    print(f"  - Frequency: {dca_config.INVESTMENT_FREQUENCY.capitalize()}")
    print(f"  - Amount per Purchase: ${dca_config.DEFAULT_INVESTMENT_AMOUNT:.2f}")
    print(f"  - Period: {dca_config.START_DATE} to {dca_config.END_DATE}")

    total_invested_all = 0
    total_value_all = 0
    dca_wins = 0
    lumpsum_wins = 0

    for symbol, results in all_results.items():
        coin_name = coin_names.get(symbol, symbol)
        dca = results['dca']
        lumpsum = results['lumpsum']
        comparison = results['comparison']

        total_invested_all += dca['total_invested']
        total_value_all += dca['current_value']

        if comparison['winner'] == 'DCA':
            dca_wins += 1
        else:
            lumpsum_wins += 1

        print("\n" + "="*70)
        print(f"{coin_name.upper()} ({symbol})")
        print("="*70)

        print(f"\nInvestment Summary:")
        print(f"  Total Invested:        ${dca['total_invested']:,.2f}")
        print(f"  Total Coins Acquired:  {dca['total_coins']:.8f}")
        print(f"  Average Cost per Coin: ${dca['average_cost']:,.2f}")

        print(f"\nCurrent Performance:")
        print(f"  Current Price:         ${dca['final_price']:,.2f}")
        print(f"  Portfolio Value:       ${dca['current_value']:,.2f}")

        pl_symbol = "+" if dca['profit_loss'] >= 0 else ""
        print(f"  Profit/Loss:           {pl_symbol}${dca['profit_loss']:,.2f} ({dca['roi_percent']:+.2f}%)")

        best, worst = find_best_worst_entries(dca['purchases'], dca['final_price'])
        if best and worst:
            print(f"\nPurchase Analysis:")
            print(f"  Best Entry:  {best['date']} @ ${best['price']:,.2f} ({best['gain_vs_current']:+.1f}% vs current)")
            print(f"  Worst Entry: {worst['date']} @ ${worst['price']:,.2f} ({worst['gain_vs_current']:+.1f}% vs current)")

        print(f"\nLump Sum Comparison:")
        print(f"  Lump Sum Value:        ${lumpsum['final_value']:,.2f}")
        print(f"  DCA Value:             ${dca['current_value']:,.2f}")

        diff_symbol = "+" if comparison['winner'] == 'DCA' else ""
        print(f"  Winner:                {comparison['winner']} ({diff_symbol}${comparison['difference']:,.2f}, {comparison['percentage_diff']:+.2f}%)")

    print("\n" + "="*70)
    print("OVERALL SUMMARY")
    print("="*70)
    print(f"Total Invested (All Coins):     ${total_invested_all:,.2f}")
    print(f"Total Portfolio Value:          ${total_value_all:,.2f}")

    overall_pl = total_value_all - total_invested_all
    overall_roi = (overall_pl / total_invested_all) * 100 if total_invested_all > 0 else 0
    pl_symbol = "+" if overall_pl >= 0 else ""
    print(f"Overall Profit/Loss:            {pl_symbol}${overall_pl:,.2f} ({overall_roi:+.2f}%)")

    print(f"\nStrategy Performance:")
    print(f"  DCA Won:      {dca_wins}/{len(all_results)} coins")
    print(f"  Lump Sum Won: {lumpsum_wins}/{len(all_results)} coins")
    print("="*70 + "\n")


def export_transactions_csv(all_results: Dict[str, Dict], coin_names: Dict[str, str]) -> str:
    """
    Export detailed transaction history to CSV

    Args:
        all_results: Dictionary with results for each coin
        coin_names: Dictionary mapping symbols to full names

    Returns:
        Path to exported CSV file
    """
    all_transactions = []

    for symbol, results in all_results.items():
        coin_name = coin_names.get(symbol, symbol)
        purchases = results['dca']['purchases']

        for purchase in purchases:
            transaction = {
                'coin_id': symbol.lower(),
                'symbol': symbol,
                'name': coin_name,
                'date': purchase['date'],
                'week_number': purchase['week_number'],
                'purchase_price': purchase['price'],
                'investment_amount': purchase['investment_amount'],
                'coins_purchased': purchase['coins_purchased'],
                'cumulative_coins': purchase['cumulative_coins'],
                'cumulative_invested': purchase['cumulative_invested'],
                'portfolio_value': purchase['portfolio_value']
            }
            all_transactions.append(transaction)

    df = pd.DataFrame(all_transactions)

    os.makedirs(dca_config.CHART_OUTPUT_DIR, exist_ok=True)

    date_str = datetime.now().strftime(dca_config.CSV_DATE_FORMAT)
    filename = f"{dca_config.TRANSACTION_CSV_PREFIX}_{date_str}.csv"
    filepath = os.path.join('data', filename)

    df.to_csv(filepath, index=False)

    return filepath


def export_metrics_csv(all_results: Dict[str, Dict], coin_names: Dict[str, str]) -> str:
    """
    Export comparative metrics to CSV

    Args:
        all_results: Dictionary with results for each coin
        coin_names: Dictionary mapping symbols to full names

    Returns:
        Path to exported CSV file
    """
    metrics_data = []

    for symbol, results in all_results.items():
        coin_name = coin_names.get(symbol, symbol)
        dca = results['dca']
        lumpsum = results['lumpsum']
        comparison = results['comparison']

        best, worst = find_best_worst_entries(dca['purchases'], dca['final_price'])

        metric = {
            'coin_id': symbol.lower(),
            'symbol': symbol,
            'name': coin_name,
            'total_invested': dca['total_invested'],
            'total_coins': dca['total_coins'],
            'avg_cost': dca['average_cost'],
            'current_price': dca['final_price'],
            'dca_portfolio_value': dca['current_value'],
            'dca_profit_loss': dca['profit_loss'],
            'dca_roi_percent': dca['roi_percent'],
            'best_entry_price': best['price'] if best else 0,
            'worst_entry_price': worst['price'] if worst else 0,
            'lumpsum_value': lumpsum['final_value'],
            'lumpsum_profit_loss': lumpsum['profit_loss'],
            'lumpsum_roi_percent': lumpsum['roi_percent'],
            'winner': comparison['winner'],
            'difference': comparison['difference'],
            'percentage_diff': comparison['percentage_diff']
        }
        metrics_data.append(metric)

    df = pd.DataFrame(metrics_data)

    date_str = datetime.now().strftime(dca_config.CSV_DATE_FORMAT)
    filename = f"{dca_config.METRICS_CSV_PREFIX}_{date_str}.csv"
    filepath = os.path.join('data', filename)

    df.to_csv(filepath, index=False)

    return filepath


def create_summary_table(all_results: Dict[str, Dict]) -> pd.DataFrame:
    """
    Create summary DataFrame for display

    Args:
        all_results: Dictionary with results for each coin

    Returns:
        Summary DataFrame
    """
    summary_data = []

    for symbol, results in all_results.items():
        dca = results['dca']
        comparison = results['comparison']

        summary_data.append({
            'Symbol': symbol,
            'Invested': f"${dca['total_invested']:,.0f}",
            'DCA Value': f"${dca['current_value']:,.0f}",
            'DCA ROI': f"{dca['roi_percent']:.1f}%",
            'Lump Sum Value': f"${results['lumpsum']['final_value']:,.0f}",
            'Winner': comparison['winner']
        })

    return pd.DataFrame(summary_data)
