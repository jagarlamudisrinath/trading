"""Configuration settings for DCA Analysis"""

from datetime import datetime

# DCA Strategy Configuration
DEFAULT_INVESTMENT_AMOUNT = 100.0  # USD per purchase
INVESTMENT_FREQUENCY = 'weekly'    # weekly, monthly, etc.

# Date Range (matching dataset)
START_DATE = '2024-12-31'
END_DATE = '2025-12-30'

# Analysis Settings
CALCULATE_LUMPSUM_COMPARISON = True
LUMPSUM_AMOUNT = None  # None = auto-calculate (total DCA amount)

# Output Settings
ENABLE_CONSOLE_REPORT = True
EXPORT_TRANSACTIONS = True
EXPORT_METRICS = True
GENERATE_CHARTS = True

# Chart Settings
CHART_OUTPUT_DIR = 'data/charts'
CHART_DPI = 150
CHART_STYLE = 'seaborn-v0_8-darkgrid'
SAVE_FORMAT = 'png'
FIGURE_SIZE = (12, 6)

# CSV Export Settings
TRANSACTION_CSV_PREFIX = 'dca_transactions'
METRICS_CSV_PREFIX = 'dca_metrics'
CSV_DATE_FORMAT = '%Y%m%d'

# Price Interpolation Settings
NEAREST_NEIGHBOR_TOLERANCE_DAYS = 3  # Use nearest candle if within this many days

# Take-Profit Strategy Settings
ENABLE_TAKE_PROFIT_ANALYSIS = True
PROFIT_TARGETS = [10, 20, 30]  # Percentage targets to test
TAKE_PROFIT_SELL_PERCENTAGE = 100  # Sell entire position (100%)
CONTINUE_BUYING_AFTER_SALE = False  # Stop buying after taking profit

# Take-Profit Export Settings
TAKE_PROFIT_TRANSACTIONS_PREFIX = 'take_profit_transactions'
TAKE_PROFIT_METRICS_PREFIX = 'take_profit_metrics'
