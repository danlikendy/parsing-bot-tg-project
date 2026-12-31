# Telegram Channel Parser Bot

[From posts to an Excel report](https://danlikendy.github.io/parsing-bot-tg-project/) · [Channel parser](src/parser/channel_parser.py) · [Report tests](tests/test_report.py)

The bot collects channel activity over a date range, groups albums and produces a formatted Excel workbook with totals, averages and post rows.

## Run locally

Use Python 3.11 and a virtual environment.

```sh
python -m pip install -r requirements.txt
python -m pip install pytest
python -m pytest tests/test_counts.py tests/test_report.py -q
```

The tests operate offline with synthetic records. For authorized channel access, copy `config/config.example.ini` to `config/config.ini`. Supply your own API ID, API hash and bot token. Run `python auth.py` locally to initialize the Telegram session, then `python main.py`. Use /start and /help in the bot. Keep the configuration, session files and exported workbooks private.

## Interpret the workbook

- A post rate equals 100 × (reactions + replies + forwards) / views. The paid count is a subset of reactions. Separate paid breakdowns depend on client support.
- The total row pools events and views from posts with positive view counts. The average row takes the arithmetic mean of their displayed post rates.
- Zero-view posts keep their raw counts and have a blank rate. Older exports may show zero instead and may count paid reactions twice.
- Albums combine item interactions using the first item's views. Rates count events per 100 views and may exceed 100. They do not measure unique subscribers.
- Emoji categories are manually assigned. Treat the labels as descriptive groups.

[Excel writer](src/utils/excel_exporter.py) · [Local configuration template](config/config.example.ini)
