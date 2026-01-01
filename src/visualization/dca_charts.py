"""Chart generation for DCA analysis"""

import os
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from datetime import datetime
from typing import List, Dict, Any
import pandas as pd

import dca_config


def setup_chart_style():
    """Configure matplotlib style"""
    try:
        plt.style.use(dca_config.CHART_STYLE)
    except:
        plt.style.use('default')


def save_chart(filename: str) -> str:
    """
    Save chart to file

    Args:
        filename: Name of file to save

    Returns:
        Full path to saved file
    """
    os.makedirs(dca_config.CHART_OUTPUT_DIR, exist_ok=True)
    filepath = os.path.join(dca_config.CHART_OUTPUT_DIR, filename)
    plt.savefig(filepath, dpi=dca_config.CHART_DPI, bbox_inches='tight')
    plt.close()
    return filepath


def plot_portfolio_value(coin_name: str, symbol: str, purchases: List[Dict], current_value: float, total_invested: float) -> str:
    """
    Plot portfolio value over time

    Args:
        coin_name: Name of cryptocurrency
        symbol: Trading symbol
        purchases: List of purchase dictionaries
        current_value: Final portfolio value
        total_invested: Total amount invested

    Returns:
        Path to saved chart
    """
    setup_chart_style()

    dates = [datetime.strptime(p['date'], '%Y-%m-%d') for p in purchases]
    portfolio_values = [p['portfolio_value'] for p in purchases]
    cumulative_invested = [p['cumulative_invested'] for p in purchases]

    fig, ax = plt.subplots(figsize=dca_config.FIGURE_SIZE)

    ax.plot(dates, portfolio_values, label='Portfolio Value', color='#2E86AB', linewidth=2)
    ax.plot(dates, cumulative_invested, label='Total Invested', color='#A23B72', linestyle='--', linewidth=2)

    ax.fill_between(dates, portfolio_values, cumulative_invested,
                      where=[pv >= ci for pv, ci in zip(portfolio_values, cumulative_invested)],
                      alpha=0.3, color='green', label='Profit')
    ax.fill_between(dates, portfolio_values, cumulative_invested,
                      where=[pv < ci for pv, ci in zip(portfolio_values, cumulative_invested)],
                      alpha=0.3, color='red', label='Loss')

    ax.set_title(f'DCA Portfolio Value - {coin_name} ({symbol})', fontsize=14, fontweight='bold')
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Value (USD)', fontsize=12)
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    plt.xticks(rotation=45)

    filename = f'{symbol.lower()}_portfolio_value.{dca_config.SAVE_FORMAT}'
    return save_chart(filename)


def plot_dca_vs_lumpsum(all_results: Dict[str, Dict]) -> str:
    """
    Create comparison bar chart for DCA vs Lump Sum across all coins

    Args:
        all_results: Dictionary with results for each coin

    Returns:
        Path to saved chart
    """
    setup_chart_style()

    coins = []
    dca_values = []
    lumpsum_values = []

    for symbol, results in all_results.items():
        coins.append(symbol)
        dca_values.append(results['dca']['current_value'])
        lumpsum_values.append(results['lumpsum']['final_value'])

    x = range(len(coins))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))

    bars1 = ax.bar([i - width/2 for i in x], dca_values, width, label='DCA', color='#2E86AB')
    bars2 = ax.bar([i + width/2 for i in x], lumpsum_values, width, label='Lump Sum', color='#F18F01')

    for i, (dca, lump) in enumerate(zip(dca_values, lumpsum_values)):
        diff_pct = ((dca - lump) / lump) * 100
        ax.text(i, max(dca, lump) * 1.02, f'{diff_pct:+.1f}%',
                ha='center', va='bottom', fontsize=9, fontweight='bold')

    ax.set_title('DCA vs Lump Sum Strategy Comparison', fontsize=14, fontweight='bold')
    ax.set_xlabel('Cryptocurrency', fontsize=12)
    ax.set_ylabel('Final Portfolio Value (USD)', fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(coins)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    filename = f'strategy_comparison.{dca_config.SAVE_FORMAT}'
    return save_chart(filename)


def plot_accumulation(coin_name: str, symbol: str, purchases: List[Dict]) -> str:
    """
    Plot coin accumulation over time

    Args:
        coin_name: Name of cryptocurrency
        symbol: Trading symbol
        purchases: List of purchase dictionaries

    Returns:
        Path to saved chart
    """
    setup_chart_style()

    dates = [datetime.strptime(p['date'], '%Y-%m-%d') for p in purchases]
    cumulative_coins = [p['cumulative_coins'] for p in purchases]

    fig, ax = plt.subplots(figsize=dca_config.FIGURE_SIZE)

    ax.fill_between(dates, cumulative_coins, alpha=0.5, color='#06A77D')
    ax.plot(dates, cumulative_coins, color='#06A77D', linewidth=2)

    ax.set_title(f'Coin Accumulation - {coin_name} ({symbol})', fontsize=14, fontweight='bold')
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel(f'{symbol} Owned', fontsize=12)
    ax.grid(True, alpha=0.3)

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    plt.xticks(rotation=45)

    filename = f'{symbol.lower()}_accumulation.{dca_config.SAVE_FORMAT}'
    return save_chart(filename)


def plot_cost_basis_vs_price(coin_name: str, symbol: str, purchases: List[Dict], coin_data: pd.DataFrame) -> str:
    """
    Plot average cost basis vs market price

    Args:
        coin_name: Name of cryptocurrency
        symbol: Trading symbol
        purchases: List of purchase dictionaries
        coin_data: DataFrame with OHLC data

    Returns:
        Path to saved chart
    """
    setup_chart_style()

    purchase_dates = [datetime.strptime(p['date'], '%Y-%m-%d') for p in purchases]
    avg_costs = []

    for i, p in enumerate(purchases):
        avg_cost = p['cumulative_invested'] / p['cumulative_coins'] if p['cumulative_coins'] > 0 else 0
        avg_costs.append(avg_cost)

    coin_data['dt'] = pd.to_datetime(coin_data['timestamp'], unit='ms')
    market_dates = coin_data['dt'].tolist()
    market_prices = coin_data['close'].tolist()

    fig, ax = plt.subplots(figsize=dca_config.FIGURE_SIZE)

    ax.plot(market_dates, market_prices, label='Market Price', color='#F18F01', linewidth=2, alpha=0.8)
    ax.plot(purchase_dates, avg_costs, label='Average Cost Basis', color='#2E86AB',
            linestyle='--', linewidth=2, marker='o', markersize=4)

    ax.set_title(f'Cost Basis vs Market Price - {coin_name} ({symbol})', fontsize=14, fontweight='bold')
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Price (USD)', fontsize=12)
    ax.legend(loc='best')
    ax.grid(True, alpha=0.3)

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d'))
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    plt.xticks(rotation=45)

    filename = f'{symbol.lower()}_cost_basis.{dca_config.SAVE_FORMAT}'
    return save_chart(filename)


def create_multi_coin_dashboard(all_results: Dict[str, Dict], all_coin_data: Dict[str, pd.DataFrame]) -> str:
    """
    Create 2x2 dashboard comparing all coins

    Args:
        all_results: Dictionary with results for each coin
        all_coin_data: Dictionary with OHLC data for each coin

    Returns:
        Path to saved chart
    """
    setup_chart_style()

    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    fig.suptitle('Multi-Coin DCA Performance Dashboard', fontsize=16, fontweight='bold')

    for idx, (symbol, results) in enumerate(all_results.items()):
        row = idx // 2
        col = idx % 2
        ax = axes[row, col]

        purchases = results['dca']['purchases']
        dates = [datetime.strptime(p['date'], '%Y-%m-%d') for p in purchases]
        portfolio_values = [p['portfolio_value'] for p in purchases]
        cumulative_invested = [p['cumulative_invested'] for p in purchases]

        ax.plot(dates, portfolio_values, label='Portfolio Value', linewidth=2)
        ax.plot(dates, cumulative_invested, label='Invested', linestyle='--', linewidth=2)

        roi = results['dca']['roi_percent']
        ax.set_title(f'{symbol} (ROI: {roi:.1f}%)', fontsize=12, fontweight='bold')
        ax.set_xlabel('Date', fontsize=10)
        ax.set_ylabel('Value (USD)', fontsize=10)
        ax.legend(loc='best', fontsize=8)
        ax.grid(True, alpha=0.3)

        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)

    plt.tight_layout()

    filename = f'multi_coin_dashboard.{dca_config.SAVE_FORMAT}'
    return save_chart(filename)
