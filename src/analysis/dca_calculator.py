"""DCA simulation and calculation engine"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any

import dca_config
from src.analysis.metrics import calculate_roi, calculate_average_cost


class DCASimulation:
    """Simulates Dollar Cost Averaging strategy for a cryptocurrency"""

    def __init__(self, coin_data: pd.DataFrame, investment_amount: float = dca_config.DEFAULT_INVESTMENT_AMOUNT):
        """
        Initialize DCA simulation

        Args:
            coin_data: DataFrame with OHLC data for single coin
            investment_amount: USD amount to invest per period
        """
        self.coin_data = coin_data.copy()
        self.investment_amount = investment_amount
        self.purchases = []
        self.total_coins = 0.0
        self.total_invested = 0.0

        self.coin_data['dt'] = pd.to_datetime(self.coin_data['timestamp'], unit='ms')
        self.coin_data = self.coin_data.sort_values('timestamp')

    def _get_purchase_price(self, target_date: datetime) -> float:
        """
        Get purchase price for a target date using nearest neighbor matching

        Args:
            target_date: Date to purchase

        Returns:
            Close price of nearest candle
        """
        target_ts = target_date.timestamp() * 1000

        time_diffs = np.abs(self.coin_data['timestamp'].values - target_ts)
        nearest_idx = np.argmin(time_diffs)

        tolerance_ms = dca_config.NEAREST_NEIGHBOR_TOLERANCE_DAYS * 24 * 3600 * 1000

        if time_diffs[nearest_idx] <= tolerance_ms:
            return float(self.coin_data.iloc[nearest_idx]['close'])

        before_idx = self.coin_data[self.coin_data['timestamp'] < target_ts].index
        after_idx = self.coin_data[self.coin_data['timestamp'] >= target_ts].index

        if len(before_idx) == 0:
            return float(self.coin_data.iloc[0]['close'])
        if len(after_idx) == 0:
            return float(self.coin_data.iloc[-1]['close'])

        before = self.coin_data.loc[before_idx[-1]]
        after = self.coin_data.loc[after_idx[0]]

        weight = (target_ts - before['timestamp']) / (after['timestamp'] - before['timestamp'])
        interpolated_price = before['close'] + weight * (after['close'] - before['close'])

        return float(interpolated_price)

    def simulate_purchases(self) -> List[Dict[str, Any]]:
        """
        Simulate weekly DCA purchases

        Returns:
            List of purchase dictionaries
        """
        start_date = datetime.strptime(dca_config.START_DATE, '%Y-%m-%d')
        end_date = datetime.strptime(dca_config.END_DATE, '%Y-%m-%d')

        current_date = start_date
        week_number = 0

        while current_date <= end_date:
            purchase_price = self._get_purchase_price(current_date)

            coins_purchased = self.investment_amount / purchase_price

            self.total_invested += self.investment_amount
            self.total_coins += coins_purchased

            current_value = self.total_coins * purchase_price

            purchase = {
                'date': current_date.strftime('%Y-%m-%d'),
                'week_number': week_number,
                'price': purchase_price,
                'investment_amount': self.investment_amount,
                'coins_purchased': coins_purchased,
                'cumulative_coins': self.total_coins,
                'cumulative_invested': self.total_invested,
                'portfolio_value': current_value
            }

            self.purchases.append(purchase)

            current_date += timedelta(days=7)
            week_number += 1

        return self.purchases

    def get_current_value(self) -> float:
        """
        Get current portfolio value

        Returns:
            Current value in USD
        """
        final_price = float(self.coin_data.iloc[-1]['close'])
        return self.total_coins * final_price

    def get_results(self) -> Dict[str, Any]:
        """
        Get complete DCA simulation results

        Returns:
            Dictionary with all metrics and data
        """
        final_price = float(self.coin_data.iloc[-1]['close'])
        current_value = self.get_current_value()
        avg_cost = calculate_average_cost(self.total_invested, self.total_coins)
        roi = calculate_roi(self.total_invested, current_value)

        return {
            'total_invested': self.total_invested,
            'total_coins': self.total_coins,
            'average_cost': avg_cost,
            'final_price': final_price,
            'current_value': current_value,
            'profit_loss': current_value - self.total_invested,
            'roi_percent': roi,
            'purchases': self.purchases,
            'num_purchases': len(self.purchases)
        }
