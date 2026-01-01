"""Financial metrics calculations for DCA analysis"""

from typing import List, Tuple, Dict, Any


def calculate_roi(total_invested: float, current_value: float) -> float:
    """
    Calculate Return on Investment percentage

    Args:
        total_invested: Total amount invested
        current_value: Current portfolio value

    Returns:
        ROI as percentage
    """
    if total_invested == 0:
        return 0.0
    return ((current_value - total_invested) / total_invested) * 100


def calculate_profit_loss(total_invested: float, current_value: float) -> Tuple[float, float]:
    """
    Calculate absolute and percentage profit/loss

    Args:
        total_invested: Total amount invested
        current_value: Current portfolio value

    Returns:
        Tuple of (absolute_profit_loss, percentage)
    """
    absolute_pl = current_value - total_invested
    percentage_pl = calculate_roi(total_invested, current_value)
    return absolute_pl, percentage_pl


def calculate_average_cost(total_invested: float, total_coins: float) -> float:
    """
    Calculate weighted average cost per coin

    Args:
        total_invested: Total amount invested
        total_coins: Total coins accumulated

    Returns:
        Average cost per coin
    """
    if total_coins == 0:
        return 0.0
    return total_invested / total_coins


def find_best_worst_entries(purchases: List[Dict[str, Any]], current_price: float) -> Tuple[Dict, Dict]:
    """
    Identify best and worst purchase points

    Args:
        purchases: List of purchase dictionaries with 'price' and 'date' keys
        current_price: Current market price

    Returns:
        Tuple of (best_purchase, worst_purchase) dictionaries
    """
    if not purchases:
        return {}, {}

    best_purchase = min(purchases, key=lambda p: p['price'])
    worst_purchase = max(purchases, key=lambda p: p['price'])

    best_purchase['gain_vs_current'] = ((current_price - best_purchase['price']) / best_purchase['price']) * 100
    worst_purchase['gain_vs_current'] = ((current_price - worst_purchase['price']) / worst_purchase['price']) * 100

    return best_purchase, worst_purchase


def calculate_strategy_comparison(dca_value: float, lumpsum_value: float, total_invested: float) -> Dict[str, Any]:
    """
    Compare DCA and lump sum strategies

    Args:
        dca_value: Final portfolio value from DCA
        lumpsum_value: Final portfolio value from lump sum
        total_invested: Total amount invested

    Returns:
        Dictionary with comparison metrics
    """
    difference = dca_value - lumpsum_value
    percentage_diff = (difference / lumpsum_value) * 100 if lumpsum_value > 0 else 0

    winner = 'DCA' if dca_value > lumpsum_value else 'Lump Sum'

    dca_roi = calculate_roi(total_invested, dca_value)
    lumpsum_roi = calculate_roi(total_invested, lumpsum_value)

    return {
        'winner': winner,
        'difference': abs(difference),
        'percentage_diff': abs(percentage_diff),
        'dca_value': dca_value,
        'lumpsum_value': lumpsum_value,
        'dca_roi': dca_roi,
        'lumpsum_roi': lumpsum_roi
    }


def calculate_take_profit_metrics(tp_results: Dict[str, Any], base_dca_results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compare take-profit strategy vs buy-and-hold DCA

    Args:
        tp_results: Results from take-profit simulation
        base_dca_results: Results from base DCA simulation

    Returns:
        Dictionary with comparison metrics
    """
    tp_value = tp_results['current_value']
    base_value = base_dca_results['current_value']

    difference = tp_value - base_value
    percentage_diff = (difference / base_value) * 100 if base_value != 0 else 0

    winner = 'Take-Profit' if tp_value > base_value else 'Buy-Hold'

    return {
        'winner': winner,
        'difference': abs(difference),
        'percentage_diff': abs(percentage_diff),
        'tp_value': tp_value,
        'base_value': base_value,
        'tp_roi': tp_results['roi_percent'],
        'base_roi': base_dca_results['roi_percent'],
        'target_hit': tp_results['target_hit'],
        'opportunity_cost': tp_results.get('opportunity_cost', 0)
    }


def calculate_opportunity_cost(sale_price: float, final_price: float, coins_sold: float) -> float:
    """
    Calculate opportunity cost from selling early

    Args:
        sale_price: Price at which position was sold
        final_price: Final market price at end of period
        coins_sold: Number of coins sold

    Returns:
        Opportunity cost (positive = missed gains, negative = avoided losses)
    """
    proceeds_from_sale = sale_price * coins_sold
    value_if_held = final_price * coins_sold
    opportunity_cost = value_if_held - proceeds_from_sale

    return opportunity_cost


def calculate_win_rate(all_coin_results: Dict[str, Dict], profit_target: int) -> float:
    """
    Calculate win rate for a specific profit target across all coins

    Args:
        all_coin_results: Dictionary with results for each coin
        profit_target: Profit target percentage to check

    Returns:
        Win rate as percentage (0-100)
    """
    total_coins = len(all_coin_results)
    if total_coins == 0:
        return 0.0

    hits = sum(1 for results in all_coin_results.values()
               if results.get(f'tp_{profit_target}', {}).get('target_hit', False))

    return (hits / total_coins) * 100


def find_optimal_target(results_dict: Dict[int, Dict[str, Any]]) -> int:
    """
    Find optimal profit target based on best performance

    Args:
        results_dict: Dictionary mapping target percentages to results

    Returns:
        Optimal profit target percentage
    """
    if not results_dict:
        return 0

    best_target = max(results_dict.items(),
                     key=lambda x: x[1].get('current_value', 0))

    return best_target[0]
