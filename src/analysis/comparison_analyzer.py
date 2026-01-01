"""Strategy comparison: DCA vs Lump Sum"""

import pandas as pd
from typing import Dict, Any

from src.analysis.metrics import calculate_roi, calculate_strategy_comparison


class LumpSumStrategy:
    """Simulates a lump sum investment strategy"""

    def __init__(self, coin_data: pd.DataFrame, total_investment: float):
        """
        Initialize lump sum strategy

        Args:
            coin_data: DataFrame with OHLC data for single coin
            total_investment: Total amount to invest at once
        """
        self.coin_data = coin_data.copy()
        self.total_investment = total_investment

        self.coin_data = self.coin_data.sort_values('timestamp')

    def calculate_returns(self) -> Dict[str, Any]:
        """
        Calculate returns from lump sum investment

        Returns:
            Dictionary with investment results
        """
        start_price = float(self.coin_data.iloc[0]['close'])
        end_price = float(self.coin_data.iloc[-1]['close'])

        coins_purchased = self.total_investment / start_price

        final_value = coins_purchased * end_price

        roi = calculate_roi(self.total_investment, final_value)

        return {
            'total_invested': self.total_investment,
            'coins_purchased': coins_purchased,
            'start_price': start_price,
            'end_price': end_price,
            'final_value': final_value,
            'profit_loss': final_value - self.total_investment,
            'roi_percent': roi
        }


class StrategyComparison:
    """Compares DCA and Lump Sum strategies"""

    @staticmethod
    def compare(dca_results: Dict[str, Any], lumpsum_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Compare DCA and lump sum strategies

        Args:
            dca_results: Results from DCA simulation
            lumpsum_results: Results from lump sum calculation

        Returns:
            Dictionary with comparison metrics
        """
        comparison = calculate_strategy_comparison(
            dca_value=dca_results['current_value'],
            lumpsum_value=lumpsum_results['final_value'],
            total_invested=dca_results['total_invested']
        )

        comparison['dca_profit_loss'] = dca_results['profit_loss']
        comparison['lumpsum_profit_loss'] = lumpsum_results['profit_loss']

        return comparison
