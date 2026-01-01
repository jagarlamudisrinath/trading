# CoinGecko OHLC Data Fetcher

A Python application to fetch daily OHLC (Open, High, Low, Close) data for the top cryptocurrencies from CoinGecko's free API and save to CSV format.

## Features

- Fetches top 10 cryptocurrencies by market cap
- Retrieves daily OHLC historical data
- Rate limiting and retry logic for reliable API access
- Exports data to timestamped CSV files
- Graceful error handling with detailed logging
- No API key required (uses CoinGecko free tier)

## Requirements

- Python 3.7+
- Dependencies listed in `requirements.txt`

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

Run the main script:

```bash
python main.py
```

The script will:
1. Fetch the top 10 cryptocurrencies by market cap
2. Retrieve 30 days of OHLC data for each coin
3. Save combined data to `data/crypto_ohlc_YYYYMMDD.csv`
4. Display a summary of the execution

## Output Format

CSV file with the following columns:

| Column | Description |
|--------|-------------|
| coin_id | CoinGecko coin identifier (e.g., "bitcoin") |
| symbol | Trading symbol (e.g., "BTC") |
| name | Full coin name (e.g., "Bitcoin") |
| timestamp | Unix timestamp in milliseconds |
| datetime | Human-readable datetime |
| open | Opening price |
| high | Highest price |
| low | Lowest price |
| close | Closing price |

Example output:
```csv
coin_id,symbol,name,timestamp,datetime,open,high,low,close
bitcoin,BTC,Bitcoin,1709395200000,2024-03-02 16:00:00,61942.0,62211.0,61721.0,61845.0
ethereum,ETH,Ethereum,1709395200000,2024-03-02 16:00:00,3250.0,3280.0,3240.0,3275.0
```

## Configuration

Edit `config.py` to customize:

- `TOP_N_COINS`: Number of top coins to fetch (default: 10)
- `VS_CURRENCY`: Currency for prices (default: "usd")
- `OHLC_DAYS`: Days of historical data (default: 30)
- `CALLS_PER_MINUTE`: API rate limit (default: 10)
- `REQUEST_DELAY_SECONDS`: Delay between requests (default: 2)

## Project Structure

```
trading/
├── src/
│   ├── __init__.py
│   ├── coingecko_client.py    # API client with rate limiting
│   ├── data_fetcher.py         # Main orchestration logic
│   └── utils.py                # CSV and formatting utilities
├── data/                       # Output directory for CSV files
├── main.py                     # Entry point script
├── config.py                   # Configuration settings
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## API Rate Limits

CoinGecko free tier limits:
- **Public API**: ~10-15 calls/minute (variable)
- **Demo API**: 30 calls/minute (requires free account)

This application is configured conservatively to stay within free tier limits:
- 10 calls per minute maximum
- 2-second delay between OHLC requests
- Total execution time: ~30 seconds for 10 coins

## Error Handling

The application includes robust error handling:
- **Rate limiting**: Automatic backoff on 429 responses
- **Retries**: Up to 3 attempts with exponential backoff
- **Graceful degradation**: Continues processing if individual coins fail
- **Detailed logging**: All errors logged with context

## Troubleshooting

### Rate Limit Errors (429)
If you encounter rate limit errors:
- Increase `REQUEST_DELAY_SECONDS` in `config.py`
- Decrease `CALLS_PER_MINUTE` in `config.py`
- Consider using CoinGecko Demo API (requires free account)

### No Data for Certain Coins
Some coins may not have OHLC data available:
- Check CoinGecko website to verify data availability
- Try increasing `OHLC_DAYS` parameter
- Some newer coins may have limited historical data

### Network Timeouts
If requests timeout frequently:
- Check your internet connection
- Increase `REQUEST_TIMEOUT` in `config.py`
- The retry logic will automatically handle transient failures

## Extending the Application

### Fetch More Coins
Change `TOP_N_COINS` in `config.py`:
```python
TOP_N_COINS = 20  # Fetch top 20 instead of 10
```

### Different Currency
Change `VS_CURRENCY` in `config.py`:
```python
VS_CURRENCY = "eur"  # Use EUR instead of USD
```

### More Historical Data
Change `OHLC_DAYS` in `config.py`:
```python
OHLC_DAYS = 90  # Fetch 90 days instead of 30
```

## License

This project is for educational and personal use. Please respect CoinGecko's API terms of service.

## Resources

- [CoinGecko API Documentation](https://www.coingecko.com/en/api/documentation)
- [CoinGecko API Pricing](https://www.coingecko.com/en/api/pricing)
