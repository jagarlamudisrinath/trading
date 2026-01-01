"""Take-profit DCA simulation engine"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

import dca_config
from src.analysis.metrics import calculate_roi, calculate_average_cost


class TakeProfitDCA:
    """Simulates Dollar Cost Averaging with take-profit exit strategy"""

    def __init__(self, coin_data: pd.DataFrame, profit_target_pct: float,
                 investment_amount: float = dca_config.DEFAULT_INVESTMENT_AMOUNT,
                 continue_buying_after_sale: bool = dca_config.CONTINUE_BUYING_AFTER_SALE):
        """
        Initialize take-profit DCA simulation

        Args:
            coin_data: DataFrame with OHLC data for single coin
            profit_target_pct: Profit target percentage (e.g., 10 for 10%)
            investment_amount: USD amount to invest per period
        """
        self.coin_data = coin_data.copy()
        self.profit_target_pct = profit_target_pct
        self.investment_amount = investment_amount
        self.purchases = []
        self.total_coins = 0.0
        self.total_invested = 0.0
        # cumulative invested over entire simulation (across sales)
        self.cumulative_invested = 0.0
        self.position_open = True
        self.sale_event = None
        self.all_sales: List[Dict[str, Any]] = []
        self.proceeds_total = 0.0
        self.continue_buying_after_sale = continue_buying_after_sale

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

    def _check_profit_target(self, current_price: float) -> bool:
        """
        Check if profit target has been hit

        Args:
            current_price: Current market price

        Returns:
            True if target hit, False otherwise
        """
        if self.total_coins == 0 or self.total_invested == 0:
            return False

        avg_cost = self.total_invested / self.total_coins
        profit_pct = ((current_price / avg_cost) - 1) * 100

        return profit_pct >= self.profit_target_pct

    def _execute_sale(self, current_date: datetime, current_price: float):
        """
        Execute sale of entire position

        Args:
            current_date: Date of sale
            current_price: Sale price
        """
        proceeds = self.total_coins * current_price
        profit = proceeds - self.total_invested
        roi = (profit / self.total_invested) * 100 if self.total_invested > 0 else 0

        sale = {
            'date': current_date.strftime('%Y-%m-%d'),
            'week_number': len(self.purchases),
            'price': current_price,
            'coins_sold': self.total_coins,
            'proceeds': proceeds,
            'profit': profit,
            'roi': roi,
            'avg_cost': self.total_invested / self.total_coins if self.total_coins > 0 else 0
        }

        # record sale
        self.sale_event = sale
        self.all_sales.append(sale)
        self.proceeds_total += proceeds

        # reset current position
        self.total_coins = 0
        self.total_invested = 0

        if not self.continue_buying_after_sale:
            self.position_open = False
        else:
            # continue buying: keep position_open True to allow further purchases
            self.position_open = True

    def simulate_purchases(self) -> List[Dict[str, Any]]:
        """
        Simulate weekly DCA purchases with take-profit exit

        Returns:
            List of purchase dictionaries
        """
        start_date = datetime.strptime(dca_config.START_DATE, '%Y-%m-%d')
        end_date = datetime.strptime(dca_config.END_DATE, '%Y-%m-%d')

        current_date = start_date
        week_number = 0

        while current_date <= end_date:
            current_price = self._get_purchase_price(current_date)

            if self.position_open:
                if self._check_profit_target(current_price):
                    self._execute_sale(current_date, current_price)
                    if not self.continue_buying_after_sale:
                        break
                else:
                    coins_purchased = self.investment_amount / current_price

                    self.total_invested += self.investment_amount
                    self.cumulative_invested += self.investment_amount
                    self.total_coins += coins_purchased

                    current_value = self.total_coins * current_price

                    purchase = {
                        'date': current_date.strftime('%Y-%m-%d'),
                        'week_number': week_number,
                        'price': current_price,
                        'investment_amount': self.investment_amount,
                        'coins_purchased': coins_purchased,
                        'cumulative_coins': self.total_coins,
                        'cumulative_invested': self.cumulative_invested,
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
        value = self.proceeds_total
        if self.total_coins > 0:
            value += self.total_coins * final_price
        return value

    def get_results(self) -> Dict[str, Any]:
        """
        Get complete take-profit DCA simulation results

        Returns:
            Dictionary with all metrics and data
        """
        final_price = float(self.coin_data.iloc[-1]['close'])
        current_value = self.get_current_value()

        if self.total_coins > 0:
            avg_cost = calculate_average_cost(self.total_invested, self.total_coins)
        elif self.all_sales:
            avg_cost = self.all_sales[-1]['avg_cost']
        else:
            avg_cost = 0

        roi = calculate_roi(self.cumulative_invested, current_value)

        # opportunity cost: difference between holding sold coins at final price vs proceeds received
        opportunity_cost = 0
        for s in self.all_sales:
            unrealized_value_if_held = s['coins_sold'] * final_price
            opportunity_cost += unrealized_value_if_held - s['proceeds']

        return {
            'profit_target_pct': self.profit_target_pct,
            'target_hit': len(self.all_sales) > 0,
            'sale_event': self.all_sales[-1] if self.all_sales else None,
            'all_sales': self.all_sales,
            'total_invested': self.cumulative_invested,
            'total_coins': self.total_coins if self.position_open else 0,
            'average_cost': avg_cost,
            'final_price': final_price,
            'current_value': current_value,
            'profit_loss': current_value - self.cumulative_invested,
            'roi_percent': roi,
            'purchases': self.purchases,
            'num_purchases': len(self.purchases),
            'opportunity_cost': opportunity_cost,
            'position_open': self.position_open
        }
