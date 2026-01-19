"""
Google Trends Data Extractor
Extracts interest over time data for multiple search terms across all countries.
Exports data to CSV format.
"""

# =============================================================================
# SECTION 1: INSTALLATION & PACKAGE LOADING
# =============================================================================

# Run this in terminal if packages not installed:
# pip install pytrends pandas

import os
import re
import time
import glob
import pandas as pd
from pytrends.request import TrendReq

# =============================================================================
# SECTION 2: HOUSEKEEPING & CONFIGURATION
# =============================================================================

# Rate limiting settings (Google may block if too fast)
REQUEST_DELAY_SECONDS = 5  # Delay between country requests
RETRY_DELAY_SECONDS = 60   # Delay if rate limited

# Retry settings for failed requests
MAX_RETRIES = 3
RETRY_BACKOFF_MULTIPLIER = 3  # Exponential backoff: 5s → 15s → 45s

# Output settings
OUTPUT_DIR = "output"  # Directory for per-term CSV files
OUTPUT_FILENAME = "google_trends_data.csv"  # Final merged file

# List of country codes (ISO 3166-1 alpha-2)
# TEST MODE (uncomment for testing):
# COUNTRY_CODES = {
#     "AR": "Argentina",
#     "FR": "France"
# }

# FULL LIST (60 countries):
COUNTRY_CODES = {
    "AF": "Afghanistan", "AL": "Albania", "DZ": "Algeria", "AR": "Argentina",
    "AU": "Australia", "AT": "Austria", "BD": "Bangladesh", "BE": "Belgium",
    "BR": "Brazil", "BG": "Bulgaria", "CA": "Canada", "CL": "Chile",
    "CN": "China", "CO": "Colombia", "HR": "Croatia", "CZ": "Czech Republic",
    "DK": "Denmark", "EG": "Egypt", "FI": "Finland", "FR": "France",
    "DE": "Germany", "GH": "Ghana", "GR": "Greece", "HK": "Hong Kong",
    "HU": "Hungary", "IN": "India", "ID": "Indonesia", "IE": "Ireland",
    "IL": "Israel", "IT": "Italy", "JP": "Japan", "KE": "Kenya",
    "MY": "Malaysia", "MX": "Mexico", "NL": "Netherlands", "NZ": "New Zealand",
    "NG": "Nigeria", "NO": "Norway", "PK": "Pakistan", "PE": "Peru",
    "PH": "Philippines", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
    "RU": "Russia", "SA": "Saudi Arabia", "SG": "Singapore", "ZA": "South Africa",
    "KR": "South Korea", "ES": "Spain", "SE": "Sweden", "CH": "Switzerland",
    "TW": "Taiwan", "TH": "Thailand", "TR": "Turkey", "UA": "Ukraine",
    "AE": "United Arab Emirates", "GB": "United Kingdom", "US": "United States",
    "VN": "Vietnam"
}

# =============================================================================
# SECTION 3: INPUT PARAMETERS (EDIT THESE)
# =============================================================================

# >>> EDIT YOUR SEARCH TERMS HERE <<<
SEARCH_TERMS = [
    "bitcoin",
    "cryptocurrency",
    "ethereum",
    "binance",
]

# Time range for data extraction
START_DATE = "2015-01"
END_DATE = "2025-12"

# Combine into pytrends timeframe format
TIMEFRAME = f"{START_DATE}-01 {END_DATE}-31"

# =============================================================================
# SECTION 4: DATA EXTRACTION FUNCTIONS
# =============================================================================

def initialize_pytrends():
    """Initialize pytrends connection."""
    return TrendReq(hl='en-US', tz=0, timeout=(10, 25))


def setup_output_directory():
    """Create output directory if it doesn't exist."""
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"Created output directory: {OUTPUT_DIR}/")


def sanitize_filename(term):
    """
    Convert search term to safe filename.
    Replaces spaces and special characters with underscores.
    """
    # Replace spaces and special chars with underscore
    safe_name = re.sub(r'[^\w\-]', '_', term.lower())
    # Remove multiple consecutive underscores
    safe_name = re.sub(r'_+', '_', safe_name)
    # Remove leading/trailing underscores
    safe_name = safe_name.strip('_')
    return safe_name


def get_term_filepath(term):
    """Get the CSV filepath for a search term."""
    return os.path.join(OUTPUT_DIR, f"{sanitize_filename(term)}.csv")


def term_already_processed(term):
    """Check if a search term has already been processed."""
    filepath = get_term_filepath(term)
    return os.path.exists(filepath)


def fetch_interest_over_time(pytrends, search_term, country_code):
    """
    Fetch interest over time for a single search term and country.
    Includes retry logic with exponential backoff.

    Args:
        pytrends: TrendReq object
        search_term: The keyword to search
        country_code: ISO country code (e.g., 'US', 'GB')

    Returns:
        DataFrame with interest data or None if no data
    """
    delay = REQUEST_DELAY_SECONDS

    for attempt in range(MAX_RETRIES):
        try:
            # Build the payload for single term
            pytrends.build_payload(
                kw_list=[search_term],
                cat=0,
                timeframe=TIMEFRAME,
                geo=country_code,
                gprop=''
            )

            # Get interest over time
            df = pytrends.interest_over_time()

            if df.empty:
                return None

            return df

        except Exception as e:
            error_str = str(e).lower()
            is_rate_limit = '429' in error_str or 'too many requests' in error_str

            if attempt < MAX_RETRIES - 1:
                if is_rate_limit:
                    print(f"\n    Rate limited! Waiting {RETRY_DELAY_SECONDS}s...")
                    time.sleep(RETRY_DELAY_SECONDS)
                else:
                    retry_delay = delay * (RETRY_BACKOFF_MULTIPLIER ** attempt)
                    print(f"\n    Error: {e}. Retry {attempt + 1}/{MAX_RETRIES} in {retry_delay}s...")
                    time.sleep(retry_delay)
            else:
                print(f"\n    Failed after {MAX_RETRIES} attempts: {e}")
                return None

    return None


def process_dataframe(df, search_term, country_code, country_name):
    """
    Process raw pytrends dataframe into desired format.

    Args:
        df: Raw dataframe from pytrends
        search_term: The search term
        country_code: ISO country code
        country_name: Full country name

    Returns:
        Processed DataFrame with columns: search_term, country, year, month, interest
    """
    if df is None or df.empty:
        return None

    # Reset index to get date as column
    df = df.reset_index()

    # Extract year and month
    df['year'] = df['date'].dt.year
    df['month'] = df['date'].dt.strftime('%B')  # Full month name (January, February, etc.)

    # Get the interest value (column name is the search term)
    df['interest'] = df[search_term]

    # Add search term and country info
    df['search_term'] = search_term
    df['country'] = country_name

    # Select and order columns
    result = df[['search_term', 'country', 'year', 'month', 'interest']].copy()

    return result


def save_term_data(term, data_frames):
    """
    Save all data for a search term to a CSV file.

    Args:
        term: The search term
        data_frames: List of DataFrames for this term
    """
    if not data_frames:
        print(f"  No data to save for '{term}'")
        return

    combined = pd.concat(data_frames, ignore_index=True)
    filepath = get_term_filepath(term)
    combined.to_csv(filepath, index=False)
    print(f"  Saved {len(combined)} rows to {filepath}")


def merge_all_files():
    """
    Merge all per-term CSV files into a single output file.

    Returns:
        Combined DataFrame with all data
    """
    pattern = os.path.join(OUTPUT_DIR, "*.csv")
    files = glob.glob(pattern)

    if not files:
        print("No CSV files found in output directory to merge.")
        return pd.DataFrame()

    print(f"\nMerging {len(files)} files from {OUTPUT_DIR}/...")

    all_dfs = []
    for filepath in sorted(files):
        df = pd.read_csv(filepath)
        all_dfs.append(df)
        print(f"  Loaded {os.path.basename(filepath)} ({len(df)} rows)")

    combined = pd.concat(all_dfs, ignore_index=True)
    print(f"Total rows after merge: {len(combined)}")

    return combined


def extract_all_data():
    """
    Main extraction function.
    Loops through all search terms and countries.
    Saves data per-term and supports resume.

    Returns:
        Combined DataFrame with all data (from merge)
    """
    # Setup output directory
    setup_output_directory()

    pytrends = initialize_pytrends()

    # Check for already processed terms
    terms_to_process = []
    skipped_terms = []
    for term in SEARCH_TERMS:
        if term_already_processed(term):
            skipped_terms.append(term)
        else:
            terms_to_process.append(term)

    total_terms = len(SEARCH_TERMS)
    total_countries = len(COUNTRY_CODES)

    print(f"Starting extraction...")
    print(f"Search terms: {total_terms} ({len(terms_to_process)} to process, {len(skipped_terms)} already done)")
    print(f"Countries: {total_countries}")
    print(f"Total requests needed: {len(terms_to_process) * total_countries}")
    print("-" * 50)

    if skipped_terms:
        print(f"\nSkipping already processed: {', '.join(skipped_terms)}")

    term_number = len(skipped_terms)  # Start counting from skipped terms

    for search_term in terms_to_process:
        term_number += 1
        print(f"\n[Term {term_number}/{total_terms}] Processing: '{search_term}'")

        term_data = []  # Collect data for this term only
        country_count = 0

        for country_code, country_name in COUNTRY_CODES.items():
            country_count += 1
            print(f"  [{country_count}/{total_countries}] {country_name}...", end=" ")

            # Fetch data with retry
            df = fetch_interest_over_time(pytrends, search_term, country_code)

            if df is not None:
                # Process into desired format
                processed_df = process_dataframe(df, search_term, country_code, country_name)

                if processed_df is not None:
                    term_data.append(processed_df)
                    print(f"OK ({len(processed_df)} rows)")
                else:
                    print("No data")
            else:
                print("No data")

            # Rate limiting delay
            time.sleep(REQUEST_DELAY_SECONDS)

        # Save this term's data immediately after all countries complete
        save_term_data(search_term, term_data)

    # Merge all term files
    print("\n" + "=" * 50)
    return merge_all_files()

# =============================================================================
# SECTION 5: EXPORT FUNCTIONS
# =============================================================================

def export_to_csv(df, filename):
    """
    Export DataFrame to CSV file.

    Args:
        df: DataFrame to export
        filename: Output filename
    """
    if df.empty:
        print("No data to export!")
        return

    df.to_csv(filename, index=False)
    print(f"\nData exported successfully!")
    print(f"Filename: {filename}")
    print(f"Total rows: {len(df)}")
    print(f"Columns: {list(df.columns)}")


def display_summary(df):
    """Display summary statistics of the extracted data."""
    if df.empty:
        return

    print("\n" + "=" * 50)
    print("DATA SUMMARY")
    print("=" * 50)
    print(f"Total records: {len(df)}")
    print(f"Search terms: {df['search_term'].nunique()}")
    print(f"Countries: {df['country'].nunique()}")
    print(f"Year range: {df['year'].min()} - {df['year'].max()}")
    print("\nSample data (first 10 rows):")
    print(df.head(10).to_string(index=False))

# =============================================================================
# SECTION 6: MAIN EXECUTION
# =============================================================================

if __name__ == "__main__":
    print("=" * 50)
    print("GOOGLE TRENDS DATA EXTRACTOR")
    print("=" * 50)
    print(f"Time range: {START_DATE} to {END_DATE}")
    print(f"Search terms: {SEARCH_TERMS}")
    print(f"Output directory: {OUTPUT_DIR}/")
    print(f"Final output: {OUTPUT_FILENAME}")
    print("=" * 50)

    # Extract data (saves per-term, merges at end)
    data = extract_all_data()

    # Display summary
    display_summary(data)

    # Export to CSV
    export_to_csv(data, OUTPUT_FILENAME)

    print("\nDone!")
