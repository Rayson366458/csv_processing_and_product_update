#Development Log:
# (Issue #1) (Unsolved) 20-7-2026: Known Issue: Lexilogical sort will return 150 > 1250 as it compares the char by char, left to right. Conversion is needed in later stage, but please note that there are also letters.
# (Issue #1) (Update) 21-7-2026: Ignore this problem uptill extra notice. The original excel sheet also use to same mechanism, which could actually allows us to check if the screening is working.
# (Issue #2) (Unsolved) 20-7-2026: Known Issue: The code is not efficient, but it works. Better algorithm can be developed.
# (Issue #3) (Solved) 20-7-2026: Known Issue: All title of column is now in numbers. Please fix it for better readability. Better search function can be developed in later stage with the aid of string.
# (Issue #3) (Solved) 21-7-2026: Now, the header are now detected by the row immediately before the first "Order" row. Naming follow such, and now it is not forced to column 6 and 7.
# (Known Problem #1) (Solved) 20-7-2026: Buy_Sell_List = [] is currently running on a corrupted mechanism, as it assumes that the input must be a number. Please fix it later.
# (Known Problem #1) (Solution) 21-7-2026 Python try except block is used to catch the error and mark it as ERROR. This will prevent the code from crashing and allow it to continue processing the rest of the data.
# (Known Problem #2) (Unsolved) 21-7-2026: Code understand / Recognition system not developed yet. Fix it at later stage! Also, include the code map at the top!
# (Issue #4) (Solved) 21-7-2026: Issue: Needa check if the sorting logic works for case like buy in the first day, sell in the second day and buy in the third day. The sorting logic should put all buy together and all sell together.
# (Issue #4) (Solution) 21-7-2026: Tested with Direction_Fliping_Test.csv. It survives the test.
# (Issue #5) (Unsolved) Restructure the code to make it more readable and maintainable. Use functions to encapsulate logic and avoid code duplication.
# (Issue #6) (Unsolved) Document input issue - input csv. Please modify in later stage when the document throwing method is confirmed!
# (Known Problem #3) (Unsolved) 21-7-2026: Lazy update: The current header are only the header for the top, yet in later rows, it might not be true that this header fits.
# (Issue #7) (Solved) Trimmed the Day/Time to Day only.
# (Issue #7) (Solution) Solved by Donald later stage code!!!
# (Issue #8) (Solved) Trimmed the Input option code to stock only. No need to keep all the execute date and price, direction attached to another part.
# (Issue #8) (Solution) Solved, it is now triggered by TRIM_OPTION_CODE, default True for only stock code detection.
# (Issue #9) (Unsolved) Bond / Warrent Past Identification- Is that a "New" Bond / Warrent by its nature?
# (Issue #10) (Solved) Put Bond into other. (Request)
# (Issue #10) (Solution) Bond is dropped from asset list.
# (Issue #11) (Unsolved) Confirm if sub-dataframe shadow referencing problem occurs. (Would sliced dataframe have reference to main dataframe)
# (Issue #12) (Solved) Update date formatting.
# (Issue #12) (Solution) Forced date to  date/month/year format.

import csv
import re
import pandas as pd
import numpy as np


def _detect_text_encoding(path):
    # Read bytes and check which decoding round-trips correctly. This avoids false
    # positives where decoding with the wrong codec does not raise but produces
    # mojibake.
    b = open(path, 'rb').read()
    for enc in ("utf-8", "cp950"):
        try:
            s = b.decode(enc)
            if s.encode(enc) == b:
                return enc
        except Exception:
            continue
    raise UnicodeDecodeError('codec', b'', 0, 1, f'Cannot decode {path} as utf-8 or cp950')


def read_csv_auto(path, **kwargs):
    enc = _detect_text_encoding(path)
    return pd.read_csv(path, encoding=enc, **kwargs)


def guard_columns(new_df, old_df, required, out_name):
    missing_new = [c for c in required if c not in new_df.columns]
    missing_old = [c for c in required if c not in old_df.columns]
    if missing_new or missing_old:
        print(f'ERROR [{out_name}]: missing required column(s) - '
              f'in new data: {missing_new}, in master: {missing_old}. '
              f'SKIPPING {out_name}.')
        return False
    return True


def assign_row_ids(df: pd.DataFrame, prefix: str) -> tuple[pd.DataFrame, int]:
    """Assign permanent row IDs to blank rows; never touch rows that already have one.

    - Creates 'row_id' column if absent (all blank).
    - Moves 'row_id' to position 0 regardless.
    - Scans existing values for r'^{prefix}-(\d{6})$'; malformed ids emit a
      warning and are excluded from the max-suffix computation.
    - Fills empty / NaN / blank cells in document order, continuing from max+1.
    - Idempotent: a second call on the same DataFrame changes nothing.

    Returns (df_with_row_ids, num_newly_assigned) where num_newly_assigned is
    the count of rows that received a fresh id in this call.
    """
    _id_pattern = re.compile(rf'^{re.escape(prefix)}-(\d{{6}})$')

    df = df.copy()
    if 'row_id' not in df.columns:
        df.insert(0, 'row_id', '')
    else:
        cols = ['row_id'] + [c for c in df.columns if c != 'row_id']
        df = df[cols]

    max_suffix = 0
    for val in df['row_id']:
        s = str(val).strip()
        if not s or s == 'nan':
            continue
        m = _id_pattern.match(s)
        if m:
            max_suffix = max(max_suffix, int(m.group(1)))
        else:
            print(f'WARNING: malformed row_id {s!r} (expected {prefix}-NNNNNN) — leaving unchanged')

    next_id = max_suffix + 1
    for idx in df.index:
        val = str(df.at[idx, 'row_id']).strip()
        if not val or val == 'nan':
            df.at[idx, 'row_id'] = f'{prefix}-{next_id:06d}'
            next_id += 1

    num_newly_assigned = next_id - (max_suffix + 1)
    return df, num_newly_assigned


# Switch: when True, trim option code (column index 6) to the underlying asset code only.
# Option code format: "stock_code execute_date execute_price call_or_put"
# If False, keep the full option code string.
TRIM_OPTION_CODE = True

### Location of the code ###

# Asset processing configuration map.
# Each asset type defines:
# - asset_type: the exact label in the incoming data
# - append: which derived fields should be appended
# - trim: whether the data should undergo trimming
# - sort_fields: the order of fields used for sorting, with symbol_col and time_col always last
# Output naming: Filtered_<ASSET_TYPE> for untrimmed CSV, Final_<ASSET_TYPE> for trimmed CSV.
ASSET_PROCESSING_MAP = {
    'Equity and Index Options': {
        'asset_type': 'Equity and Index Options',
        'append': ['buy_sell', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'Call/Put', 'time_col'],
    },
    'Forex': {
        'asset_type': 'Forex',
        'append': ['buy_sell'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'time_col'],
    },
    'Futures': {
        'asset_type': 'Futures',
        'append': ['buy_sell'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'time_col'],
    },
    'Options (Future Style)': {
        'asset_type': 'Options (Future Style)',
        'append': ['buy_sell', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'Call/Put', 'time_col'],
    },
    'Options On Futures': {
        'asset_type': 'Options On Futures',
        'append': ['buy_sell', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'Call/Put', 'time_col'],
    },
    'Stocks': {
        'asset_type': 'Stocks',
        'append': ['buy_sell'],
        'trim': False,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'time_col'],
    },
    'Else': {
        'asset_type': 'Else',
        'append': [],
        'trim': False,
        'sort_fields': ['symbol_col', 'time_col'],
    },
}

# *********PLEASE CHANGE THE SOURCE PATH TO YOUR OWN FILE PATH*********

source_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\F5168316_consol_202510_202510_AS_Fv2_07ebd1059d1313d5dac338fbe69f0b00.csv'

old_equity_index_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (Option).csv'
old_forex_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (Forex).csv'
old_futures_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (futures).csv'
old_options_on_futures_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (Options on futures).csv'
old_stocks_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (stock).csv'
old_options_future_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (Options Future Style).csv'
old_others_path = r'Y:\AM\Rayson & Donald\產品盡職調查評估\Data_Cleaning_Full\Data_Cleaning\產品盡職調查評估 (Others).csv'
# Code for a pairing list of asset type and the corresponding classification function #
# Code to detect the current header name list and the corresponding column index #
# Code for header to be implement instead of pure number # (Task 1)
# Code for currently available asset type #

# Function Name: classify_direction
## Classify each row based on the 9th field and output one of two label sets.
#
# Parameters
# - df_name: pandas.DataFrame or similar iterable of rows. Each row is
#   expected to be indexable (via `itertuples`) and contain at least
#   the 9th field (index 8) which is parsed as a numeric value.
# - mode: string, either 'buy_sell' or 'long_short'.
#
# Returns
# - list[str]: same length as number of rows in `df_name`, each entry is:
#   - 'Buy'/'Sell' if mode='buy_sell'
#   - 'Long'/'Short' if mode='long_short'
#   - np.nan for non-numeric, zero, or missing values.
#
# e.g. classify_direction(df_stocks, mode='buy_sell')
#      classify_direction(df_equity_index, mode='long_short')
#
# Expected output: ['Buy', 'Sell', np.nan, 'Buy', ...] / ['Long', 'Short', np.nan, 'Long', ...] / error code appears

def classify_direction(df_name, mode='buy_sell'):
    if mode not in {'buy_sell', 'long_short'}:
        raise ValueError("mode must be 'buy_sell' or 'long_short'")

    label_map = {
        'buy_sell': {True: 'Sell', False: 'Buy'},
        'long_short': {True: 'Short', False: 'Long'},
    }
    output = []
    for row in df_name.itertuples(index=False):
        if len(row) > 8:
            value = str(row[8]).strip()
            num = pd.to_numeric(value.replace(",", ""), errors='coerce')
            if pd.isna(num) or num == 0:
                output.append(np.nan)
            else:
                output.append(label_map[mode][num < 0])
        else:
            output.append(np.nan)
    return output

# Compatibility wrappers for existing names

def classify_buy_sell(df_name):
    # Expected output example: ['Buy', 'Sell', np.nan, 'Buy', ...]
    return classify_direction(df_name, mode='buy_sell')


def classify_long_short(df_name):
    # Expected output example: ['Long', 'Short', np.nan, 'Long', ...]
    return classify_direction(df_name, mode='long_short')

# Function Name: classify_call_put
## Classify each row as 'P' (Put), 'C' (Call), or np.nan based on the identifier in the 7th field.
#
# Parameters
# - df_name: pandas.DataFrame or iterable of rows. Uses the 7th field
#   (index 6) and inspects its last character: 'P' -> Put, 'C' -> Call.
#
# Returns
# - list[str]: 'P' (Put), 'C' (Call), or np.nan for invalid/missing values.
# e.g. classify_call_put(df_options), where df_options is a DataFrame of option rows.
# e.g. output: ['C', 'P', np.nan, 'C', ...]

def classify_call_put(df_name):
    Call_Put_List = []
    for row in df_name.itertuples(index=False):
        if len(row) > 6:
            value = str(row[6]).strip()
            try:
                Indentifier = value[-1]  # Get the last character of the string
                if pd.isna(Indentifier):
                    Call_Put_List.append(np.nan)
                elif Indentifier == 'P':
                    Call_Put_List.append("P")
                elif Indentifier == 'C':
                    Call_Put_List.append("C")
                else:
                    Call_Put_List.append(np.nan)
            except ValueError:
                Call_Put_List.append(np.nan)
        else:
            Call_Put_List.append(np.nan)
    return Call_Put_List

# Function Name: normalize_header_row
## Normalize a raw header row from the CSV into a list of column names.
#
# Parameters
# - header_row: sequence (list/tuple) of strings representing the header
#   row extracted from the source CSV.
#
# Returns
# - list[str]: cleaned column names; empty header cells are replaced
#   with their numeric index as string.
# e.g. normalize_header_row(header_row), where header_row is a list of header name extracted from the csv, e.g. ["Trades", "Header", "DataDiscriminator",...]
# e.g. Output: A list of names, post ,strip(). If something weird/ empty string is extracted from csv (e.g. ""), the position number (3rd column -> 2 would be its position number) will be output. e.g. input: ["Header1", ""], output ["Header1", 1]


def normalize_header_row(header_row):
    names = []
    for idx, value in enumerate(header_row):
        text = str(value).strip()
        if text:
            names.append(text)
        else:
            names.append(str(idx))
    return names

# Function: build_dataframe_from_rows
## Build a pandas DataFrame from ragged CSV rows using the provided header.
#
# Parameters
# - rows: iterable of row sequences (lists/tuples) extracted from the CSV.
# - header_names: list[str] representing the header names (may be shorter
#   than some rows).
#
# Behavior
# - Pads rows to the maximum width found across `rows`.
# - If a row has more columns than `header_names`, the extra columns are
#   assigned numeric string names and an alert is printed.
#
# Returns
# - (DataFrame, list[str]): the created DataFrame and the final list of
#   column names used.
# e.g. build_dataframe_from_rows(filtered_rows, header_names), where filtered_rows is a list of list, e.g. [["Trades", "Data", "Order",...],["Trades", "Data", "Order",...],...]. Be alerted that it is the "rows" input, different from row (without "s") at later stage.
# e.g. output: dataframe, list of updated column name. i.e. "Header1": ["Order","Order"], "Header2": ["Item1","Item2"] (df) and ["Header1", "Header2",...]

def build_dataframe_from_rows(rows, header_names):
        max_rows_cols = max((len(row) for row in rows), default=0) # Becareful on "rows" and "row"!!! "rows" is list of list, row is one of the list in "rows"
        max_cols = max(max_rows_cols, len(header_names))
        column_names = list(header_names) + [str(i) for i in range(len(header_names), max_cols)]
        if max_cols > len(header_names):
                extra = column_names[len(header_names):]
                print(f'ALERT: {len(extra)} data column(s) exceed the header width; extra columns will use numeric names: {extra}')
        padded = [row + [''] * (max_cols - len(row)) for row in rows]
        df = pd.DataFrame(padded, columns=column_names)
        return df, column_names


filtered_rows = []
header_row = None
prev_row = None
with open(source_path, newline='', encoding=_detect_text_encoding(source_path)) as input_csv:
    reader = csv.reader(input_csv, skipinitialspace=True)
    for row in reader: # row is now a list of data, like ["Trades", "Data", "Order", ...]
        if len(row) > 2 and str(row[2]).strip() == 'Order':
            if header_row is None:
                if prev_row is None:
                    print('WARNING: No header row found before the first Order row. Using numeric column names.') # Noted that prev_row = None only happens when it is the first line of the code. Becareful on the identation on how it is looped~
                else:
                    header_row = prev_row
            filtered_rows.append(row)
        prev_row = row

print('Filtered rows count:', len(filtered_rows))

if filtered_rows:
    if header_row is None:
        header_names = [str(i) for i in range(max((len(row) for row in filtered_rows), default=0))]
        print('WARNING: Header row was not detected. Output will use numeric names.')
    else:
        header_names = normalize_header_row(header_row)

    df, column_names = build_dataframe_from_rows(filtered_rows, header_names)
    print(df.head().to_string(index=False))
    df.to_csv('trial_filtered.csv', index=False, header=True)
    print('Wrote filtered rows to trial_filtered.csv')

    # Prefer explicit header names for key columns when available
    def _find_column_by_names(target_name):
        names_lower = [c.lower() for c in column_names]
        for target in target_name:
            try:
                idx = names_lower.index(target.lower())
                return column_names[idx]
            except ValueError:
                continue
        return None

    symbol_col = _find_column_by_names(['Symbol'])
    time_col = _find_column_by_names(['Date/Time'])

    # Fallback to positional columns 6 and 7 if names not found
    if symbol_col is None:
        if len(column_names) > 6:
            symbol_col = column_names[6]
            print(f'WARNING: "Symbol" column not found; falling back to column index 6 with name "{symbol_col}"')
        else:
            symbol_col = 6
            print('ERROR: "Symbol" column not found and column 6 does not exist; using index 6')

    if time_col is None:
        if len(column_names) > 7:
            time_col = column_names[7]
            print(f'WARNING: "Date/Time" column not found; falling back to column index 7 with name "{time_col}"')
        else:
            time_col = 7
            print('ERROR: "Date/Time" column not found and column 7 does not exist; using index 7')

    # As per asset type.
    if df is not None:
        padded = df.values.tolist()
        asset_buckets = {asset: [] for asset in ASSET_PROCESSING_MAP}
        asset_buckets['Else'] = []

        for row in padded:
            asset_label = str(row[3]).strip() if len(row) > 3 else ''
            if asset_label in ASSET_PROCESSING_MAP:
                asset_buckets[asset_label].append(row)
            else:
                asset_buckets['Else'].append(row)

        for asset_name, bucket in asset_buckets.items():
            count = len(bucket)
            print(f'Filtered {asset_name.lower()} count: {count}')

        def _normalize_asset_name(asset_name):
            safe_name = asset_name.replace(' ', '_').replace('(', '').replace(')', '').replace('/', '_').replace('-', '_')
            while '__' in safe_name:
                safe_name = safe_name.replace('__', '_')
            return safe_name.strip('_').lower()

        def _trim_option_code_column(df):
            if df.shape[1] > 6:
                df.iloc[:, 6] = df.iloc[:, 6].astype(str).apply(lambda v: v.split()[0] if str(v).strip() else v)

        def _append_derived_columns(df, asset_info):
            derived_columns = []
            for append_key in asset_info.get('append', []):
                if append_key == 'buy_sell':
                    column_name = 'Buy/Sell'
                    df[column_name] = classify_direction(df, mode='buy_sell')
                elif append_key == 'long_short':
                    column_name = 'Long/Short'
                    df[column_name] = classify_direction(df, mode='long_short')
                elif append_key == 'put_call':
                    column_name = 'Call/Put'
                    df[column_name] = classify_call_put(df)
                else:
                    continue
                derived_columns.append(column_name)
            return derived_columns

        def _build_asset_dataframe(bucket_rows):
            max_cols = max((len(row) for row in bucket_rows), default=0)
            padded_rows = [row + [''] * (max_cols - len(row)) for row in bucket_rows]
            return pd.DataFrame(padded_rows, columns=column_names[:max_cols])

        # Legacy variable mapping for backward compatibility
        LEGACY_DF_MAP = {
            'Equity and Index Options': 'df_final_equity_index',
            'Forex': 'df_final_forex',
            'Futures': 'df_final_futures',
            'Options (Future Style)': 'df_final_options_future',
            'Options On Futures': 'df_final_options_on_futures',
            'Stocks': 'df_final_stocks',
            'Else': 'df_final_else',
        }

        for asset_name, bucket in asset_buckets.items():
            if not bucket:
                if asset_name != 'Else':
                    print(f'No rows found with "{asset_name}" in the fourth column.')
                continue

            df_asset = _build_asset_dataframe(bucket)
            asset_info = ASSET_PROCESSING_MAP.get(asset_name, {'append': [], 'trim': False, 'sort_fields': ['symbol_col', 'time_col']})
            derived_columns = _append_derived_columns(df_asset, asset_info)

            if asset_info.get('trim', False) and TRIM_OPTION_CODE:
                _trim_option_code_column(df_asset)

            for derived_column in derived_columns:
                error_count = df_asset[derived_column].isna().sum()
                if error_count:
                    print(f'{error_count} rows in "{asset_name}" had invalid or zero values for "{derived_column}" and were left blank (NaN)')

            sort_columns = []
            for sort_field in asset_info.get('sort_fields', []):
                if sort_field == 'symbol_col':
                    sort_columns.append(symbol_col)
                elif sort_field == 'time_col':
                    sort_columns.append(time_col)
                else:
                    sort_columns.append(sort_field)

            try:
                df_sorted_asset = df_asset.sort_values(by=sort_columns, ascending=True)
            except Exception as exc:
                print(f'WARNING: Unable to sort {asset_name} rows by {sort_columns}: {exc}')
                df_sorted_asset = df_asset

            filtered_filename = f'trial_filtered_{_normalize_asset_name(asset_name)}.csv'
            df_sorted_asset.to_csv(filtered_filename, index=False, header=True)
            print(f'Wrote filtered {asset_name.lower()} to {filtered_filename}')

            # Produce a final dataframe for downstream code to consume.
            if derived_columns:
                dedupe_subset = [symbol_col] + derived_columns
                df_final_asset = df_sorted_asset.drop_duplicates(subset=dedupe_subset, keep='first', inplace=False)
                print(df_final_asset.head().to_string(index=False))
            else:
                # If no derived columns, treat the sorted dataframe as the final one.
                df_final_asset = df_sorted_asset

            # Write a final CSV for non-Else assets; keep Else available as df_final_else for backward compatibility
            if asset_name != '':
                final_filename = f'final_{_normalize_asset_name(asset_name)}.csv'
                df_final_asset.to_csv(final_filename, index=False, header=True)

            # Expose legacy variable names in the module globals for backward compatibility
            legacy_var = LEGACY_DF_MAP.get(asset_name)
            if legacy_var:
                globals()[legacy_var] = df_final_asset

        # Ensure all legacy names exist (create empty DataFrames if absent)
        for asset_label, legacy_var in LEGACY_DF_MAP.items():
            if legacy_var not in globals():
                try:
                    globals()[legacy_var] = pd.DataFrame(columns=column_names)
                except Exception:
                    globals()[legacy_var] = pd.DataFrame()

else:
    print('No rows found with "Order" in the third column.')

columns_map = {0: "Trades",1: "Header",2: "DataDiscriminator",3: "Asset Category",4: "Currency",5: "Account",
6: "Symbol",7: "Date/Time",8: "Quantity",9: "T. Price",10: "C. Price",11: "Proceeds",12: "Comm/Fee",
13: "Basis",14: "Realized P/L",15: "MTM P/L",16: "Code"}
df_final_equity_index.rename(columns=columns_map, inplace=True)
df_final_equity_index.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_equity_index['Symbol'] = df_final_equity_index['Symbol'].str.split().str[0]  # Keep only the first part of the Symbol column
df_final_forex.rename(columns=columns_map, inplace=True)
df_final_forex.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_futures.rename(columns=columns_map, inplace=True)
df_final_futures.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_options_future.rename(columns=columns_map, inplace=True)
df_final_options_future.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_options_on_futures.rename(columns=columns_map, inplace=True)
df_final_options_on_futures.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_stocks = df_final_stocks.copy().rename(columns=columns_map, inplace=False)
df_final_stocks.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
df_final_else.rename(columns=columns_map, inplace=True)
df_final_else.rename(columns={'Buy/Sell': 'Nature of transaction', 'Long/Short': 'Nature of transaction'}, inplace=True)

df_old_equity_index = read_csv_auto(old_equity_index_path)
df_old_forex = read_csv_auto(old_forex_path)
df_old_futures = read_csv_auto(old_futures_path)
df_old_options_on_futures = read_csv_auto(old_options_on_futures_path)
df_old_stocks = read_csv_auto(old_stocks_path)
df_old_options_future = read_csv_auto(old_options_future_path)
df_old_others = read_csv_auto(old_others_path)
# Ensure every master carries a 'Currency' column so the broker's currency (already present in
# each df_final_*) survives the reindex below. Historical rows stay blank; new rows get filled.
for _master in [df_old_forex, df_old_futures, df_old_stocks, df_old_equity_index,
                df_old_options_on_futures, df_old_options_future, df_old_others]:
    if 'Currency' not in _master.columns:
        _master['Currency'] = ''
old_list = [df_old_forex, df_old_futures,df_old_stocks, df_old_others]
new_list = [df_final_forex, df_final_futures, df_final_stocks]
old_option_list = [df_old_equity_index, df_old_options_on_futures, df_old_options_future]
new_option_list = [df_final_equity_index, df_final_options_on_futures, df_final_options_future]
new_list.append(df_final_else)
for df in new_list + new_option_list:
    df['Date/Time'] = pd.to_datetime(df['Date/Time'], errors='coerce').dt.strftime('%d/%m/%Y')
    df.rename(columns={'Date/Time': 'Trade Date'}, inplace=True)

# FOREX
required_cols_forex = ['Symbol', 'Nature of transaction', 'Trade Date']
if guard_columns(df_final_forex, df_old_forex, required_cols_forex, 'forex'):
    new_keys = pd.MultiIndex.from_frame(df_final_forex[['Symbol', 'Nature of transaction']])
    old_keys = pd.MultiIndex.from_frame(df_old_forex[['Symbol', 'Nature of transaction']])
    new_only_rows = df_final_forex[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_forex.columns, fill_value=np.nan)
    df_old_forex = pd.concat([df_old_forex, new_only_rows], ignore_index=True)
    df_old_forex, num_newly_assigned = assign_row_ids(df_old_forex, 'FX')
    print(f'test_forex.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_forex)} rows total')
    df_old_forex.to_csv('test_forex.csv', index=False, encoding='utf-8')

# FUTURES
required_cols_futures = ['Symbol', 'Nature of transaction', 'Trade Date']
if guard_columns(df_final_futures, df_old_futures, required_cols_futures, 'futures'):
    new_keys = pd.MultiIndex.from_frame(df_final_futures[['Symbol', 'Nature of transaction']])
    old_keys = pd.MultiIndex.from_frame(df_old_futures[['Symbol', 'Nature of transaction']])
    new_only_rows = df_final_futures[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_futures.columns, fill_value=np.nan)
    df_old_futures = pd.concat([df_old_futures, new_only_rows], ignore_index=True)
    df_old_futures, num_newly_assigned = assign_row_ids(df_old_futures, 'FUT')
    print(f'test_futures.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_futures)} rows total')
    df_old_futures.to_csv('test_futures.csv', index=False, encoding='utf-8')

df_final_stocks.rename(columns={'Trade Date' : 'date'}, inplace=True)
# STOCKS (note: date column check happens AFTER rename to 'date')
required_cols_stocks = ['Symbol', 'Nature of transaction', 'date']
if guard_columns(df_final_stocks, df_old_stocks, required_cols_stocks, 'stocks'):
    new_keys = pd.MultiIndex.from_frame(df_final_stocks[['Symbol', 'Nature of transaction']])
    old_keys = pd.MultiIndex.from_frame(df_old_stocks[['Symbol', 'Nature of transaction']])
    new_only_rows = df_final_stocks[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_stocks.columns, fill_value=np.nan)
    df_old_stocks = pd.concat([df_old_stocks, new_only_rows], ignore_index=True)
    df_old_stocks, num_newly_assigned = assign_row_ids(df_old_stocks, 'STK')
    print(f'test_stocks.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_stocks)} rows total')
    df_old_stocks.to_csv('test_stocks.csv', index=False, encoding='utf-8')  


# EQUITY INDEX
required_cols_equity_index = ['Symbol', 'Nature of transaction', 'Call/Put', 'Trade Date']
if guard_columns(df_final_equity_index, df_old_equity_index, required_cols_equity_index, 'equity_index'):
    new_keys = pd.MultiIndex.from_frame(df_final_equity_index[['Symbol', 'Nature of transaction', 'Call/Put']])
    old_keys = pd.MultiIndex.from_frame(df_old_equity_index[['Symbol', 'Nature of transaction', 'Call/Put']])
    new_only_rows = df_final_equity_index[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_equity_index.columns, fill_value=np.nan)
    df_old_equity_index = pd.concat([df_old_equity_index, new_only_rows], ignore_index=True)
    df_old_equity_index, num_newly_assigned = assign_row_ids(df_old_equity_index, 'EIO')
    print(f'test_equity_index.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_equity_index)} rows total')
    df_old_equity_index.to_csv('test_equity_index.csv', index=False, encoding='utf-8')

# OPTIONS ON FUTURES
required_cols_options_on_futures = ['Symbol', 'Nature of transaction', 'Call/Put', 'Trade Date']
if guard_columns(df_final_options_on_futures, df_old_options_on_futures, required_cols_options_on_futures, 'options_on_futures'):
    new_keys = pd.MultiIndex.from_frame(df_final_options_on_futures[['Symbol', 'Nature of transaction', 'Call/Put']])
    old_keys = pd.MultiIndex.from_frame(df_old_options_on_futures[['Symbol', 'Nature of transaction', 'Call/Put']])
    new_only_rows = df_final_options_on_futures[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_options_on_futures.columns, fill_value=np.nan)
    df_old_options_on_futures = pd.concat([df_old_options_on_futures, new_only_rows], ignore_index=True)
    df_old_options_on_futures, num_newly_assigned = assign_row_ids(df_old_options_on_futures, 'OOF')
    print(f'test_options_on_futures.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_options_on_futures)} rows total')
    df_old_options_on_futures.to_csv('test_options_on_futures.csv', index=False, encoding='utf-8')

# OPTIONS FUTURE STYLE
required_cols_options_future = ['Symbol', 'Nature of transaction', 'Call/Put', 'Trade Date']
if guard_columns(df_final_options_future, df_old_options_future, required_cols_options_future, 'options_future'):
    new_keys = pd.MultiIndex.from_frame(df_final_options_future[['Symbol', 'Nature of transaction', 'Call/Put']])
    old_keys = pd.MultiIndex.from_frame(df_old_options_future[['Symbol', 'Nature of transaction', 'Call/Put']])
    new_only_rows = df_final_options_future[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_options_future.columns, fill_value=np.nan)
    df_old_options_future = pd.concat([df_old_options_future, new_only_rows], ignore_index=True)
    df_old_options_future, num_newly_assigned = assign_row_ids(df_old_options_future, 'OFS')
    print(f'test_options_future.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_options_future)} rows total')
    df_old_options_future.to_csv('test_options_future.csv', index=False, encoding='utf-8')


df_final_else.rename(columns= columns_map, inplace=True)
if 'Buy/Sell' in df_final_else.columns:
    df_final_else.rename(columns={'Buy/Sell': 'Nature of transaction'}, inplace=True)
else:
    df_final_else['Nature of transaction'] = pd.Series()
if 'Call/Put' not in df_final_else.columns:
    df_final_else['Call/Put'] = pd.Series()
# OTHERS
required_cols_others = ['Symbol', 'Nature of transaction', 'Call/Put', 'Trade Date']
if guard_columns(df_final_else, df_old_others, required_cols_others, 'others'):
    new_keys = pd.MultiIndex.from_frame(df_final_else[['Symbol', 'Nature of transaction', 'Call/Put']])
    old_keys = pd.MultiIndex.from_frame(df_old_others[['Symbol', 'Nature of transaction', 'Call/Put']])
    new_only_rows = df_final_else[~new_keys.isin(old_keys)].copy().reindex(columns=df_old_others.columns, fill_value=np.nan)
    df_old_others = pd.concat([df_old_others, new_only_rows], ignore_index=True)
    df_old_others, num_newly_assigned = assign_row_ids(df_old_others, 'OTH')
    print(f'test_others.csv: {len(new_only_rows)} new rows appended, {num_newly_assigned} new '
          f'row_ids, {len(df_old_others)} rows total')
    df_old_others.to_csv('test_others.csv', index=False, encoding='utf-8')