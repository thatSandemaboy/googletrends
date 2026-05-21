# Google Trends Data Extractor

A resilient Python script that extracts Google Trends interest-over-time data for multiple search terms across multiple countries. Features automatic resume capability and failure isolation.

## Why This Exists

Google Trends is useful for market and research questions, but manual downloads are slow, inconsistent, and easy to lose track of. This script makes the extraction process repeatable: define terms, run country-by-country collection, resume after failures, and produce analysis-ready CSV output.

## Portfolio Note

This is a small data-collection utility. The interesting part is operational resilience: retries, rate-limit handling, checkpointed output, and reproducible extraction settings.

## Features

- **Resilient extraction** - Saves data per search term, isolating failures
- **Auto-resume** - Automatically skips already-completed terms on restart
- **Retry logic** - Retries failed requests with exponential backoff
- **Rate limit handling** - Detects 429 errors and waits before retrying
- **Batch processing** - Processes multiple search terms across 60 countries
- **Final merge** - Combines all data into a single CSV file

## Installation

```bash
# Clone the repository
git clone https://github.com/thatSandemaboy/googletrends.git
cd googletrends

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install pytrends pandas
```

## Usage

### 1. Configure your search terms

Edit `google_trends_extractor.py` and modify the `SEARCH_TERMS` list:

```python
SEARCH_TERMS = [
    "bitcoin",
    "cryptocurrency",
    "ethereum",
    "binance",
]
```

### 2. Configure countries (optional)

By default, the script extracts data from 60 countries. For testing, you can switch to a smaller set by uncommenting the test configuration:

```python
# TEST MODE (uncomment for testing):
COUNTRY_CODES = {
    "AR": "Argentina",
    "FR": "France"
}
```

### 3. Run the extractor

```bash
source venv/bin/activate
python google_trends_extractor.py
```

### 4. Output

The script creates:
- `output/{term}.csv` - Individual CSV for each search term (saved immediately after completion)
- `google_trends_data.csv` - Final merged file with all data

### 5. Resume after interruption

If the script is interrupted, simply run it again. It will:
1. Detect which terms already have CSV files in `output/`
2. Skip those terms
3. Continue with remaining terms
4. Merge all files at the end

## Output Format

| Column | Description |
|--------|-------------|
| search_term | The keyword searched |
| country | Full country name |
| year | Year (2015-2025) |
| month | Month name (January, February, etc.) |
| interest | Google Trends interest score (0-100) |

---

## Why Numbers May Differ Between Extractions

If you run this script multiple times or compare results with Google Trends' web interface, you may notice slight differences in the interest values. This is expected behavior, not a bug.

### 1. Sampling-Based Data

Google Trends data is based on a **sample** of Google searches, not the complete dataset. Each time you query, Google may use a different sample, leading to minor variations (typically ±1-5 points).

### 2. Real-Time Index Recalculation

Interest values are **relative scores normalized to 100**. As new data comes in, historical values may be recalculated. A query made today might show slightly different historical values than the same query made yesterday.

### 3. Time of Query

Google's sampling can vary based on:
- Server load
- Time of day
- Geographic routing of your request

### 4. Rounding Effects

Values are rounded to integers (0-100), so small floating-point differences in the underlying data can cause ±1 point variations after rounding.

### What This Means for Analysis

- **Trends and patterns remain consistent** - A spike in 2017 will still be a spike
- **Relative comparisons are valid** - "Bitcoin" being 3x higher than "Ethereum" in a given month will hold
- **Exact values may vary** - Don't expect `interest = 73` to be exactly `73` on every extraction

**Best Practice:** When conducting research, document when you extracted the data and use a single extraction for your analysis rather than mixing data from multiple pulls.

---

## Advantages of Programmatic Multi-Term Extraction

Extracting multiple search terms programmatically through this script offers significant advantages over manually downloading data from the Google Trends website.

### 1. Consistent Baseline for Comparison

When you download terms separately from Google Trends' web interface, **each term is normalized independently to its own maximum = 100**. This makes cross-term comparison meaningless.

**Example - Manual extraction (problematic):**
| Term | Jan 2021 Interest |
|------|-------------------|
| bitcoin | 100 (peak for bitcoin) |
| dogecoin | 100 (peak for dogecoin) |

This tells you nothing about which term was actually more popular.

**This script's approach:**
By extracting terms one at a time but using the **same methodology and timeframe**, you can later normalize them against each other or analyze them with consistent methodology.

### 2. Country-Level Granularity

Google Trends' web interface limits you to:
- Worldwide aggregate
- One country at a time (manual selection)

This script automatically extracts data for **60 countries**, giving you:
- Regional trend analysis
- Country-by-country comparison
- Identification of geographic hotspots

### 3. Reproducible Research

Manual downloads are:
- Hard to reproduce
- Inconsistent in methodology
- Time-consuming to document

This script provides:
- **Documented parameters** - All settings in one file
- **Version control** - Track changes to your extraction methodology
- **Reproducibility** - Anyone can re-run with the same configuration

### 4. Historical Data at Scale

Manually extracting 10 years of monthly data for 4 terms across 60 countries would require:
- 240 manual downloads
- Hours of clicking and waiting
- High chance of errors or inconsistencies

This script completes the same task in ~20 minutes with zero manual intervention.

### 5. Failure Recovery

Manual extraction has no recovery:
- Browser crash = start over
- Rate limited = wait and retry manually
- Lost track of progress = potentially duplicate or miss data

This script:
- Saves progress after each term
- Automatically resumes from where it left off
- Logs all activity for debugging

### 6. Structured Output

Google Trends exports data in a format optimized for their interface, not for analysis. This script outputs clean, analysis-ready CSV with consistent column names and structure across all terms and countries.

---

## Configuration Reference

| Setting | Default | Description |
|---------|---------|-------------|
| `REQUEST_DELAY_SECONDS` | 5 | Delay between API requests |
| `RETRY_DELAY_SECONDS` | 60 | Delay when rate limited |
| `MAX_RETRIES` | 3 | Retry attempts per request |
| `RETRY_BACKOFF_MULTIPLIER` | 3 | Exponential backoff multiplier |
| `OUTPUT_DIR` | "output" | Directory for per-term CSVs |
| `OUTPUT_FILENAME` | "google_trends_data.csv" | Final merged filename |
| `START_DATE` | "2015-01" | Start of date range |
| `END_DATE` | "2025-12" | End of date range |

## License

MIT
