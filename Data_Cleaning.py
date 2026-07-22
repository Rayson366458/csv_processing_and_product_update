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

import csv
import pandas as pd

# Switch: when True, trim option code (column index 6) to the underlying asset code only.
# Option code format: "stock_code execute_date execute_price call_or_put"
# If False, keep the full option code string.
TRIM_OPTION_CODE = True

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
        'append': ['long_short', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Long/Short', 'Call/Put', 'time_col'],
    },
    'Forex': {
        'asset_type': 'Forex',
        'append': ['buy_sell'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Buy/Sell', 'time_col'],
    },
    'Futures': {
        'asset_type': 'Futures',
        'append': ['long_short'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Long/Short', 'time_col'],
    },
    'Options (Future Style)': {
        'asset_type': 'Options (Future Style)',
        'append': ['long_short', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Long/Short', 'Call/Put', 'time_col'],
    },
    'Options On Futures': {
        'asset_type': 'Options On Futures',
        'append': ['long_short', 'put_call'],
        'trim': True,
        'sort_fields': ['symbol_col', 'Long/Short', 'Call/Put', 'time_col'],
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
source_path = "Y:\AM\Rayson & Donald\產品盡職調查評估\F5_Local_Trial.csv"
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
#   - 'ERROR' for non-numeric, zero, or missing values.
#
# e.g. classify_direction(df_stocks, mode='buy_sell')
#      classify_direction(df_equity_index, mode='long_short')
#
# Expected output: ['Buy', 'Sell', 'ERROR', 'Buy', ...] / ['Long', 'Short', 'ERROR', 'Long', ...] / error code appears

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
                output.append("ERROR")
            else:
                output.append(label_map[mode][num < 0])
        else:
            output.append("ERROR")
    return output

# Compatibility wrappers for existing names

def classify_buy_sell(df_name):
    # Expected output example: ['Buy', 'Sell', 'ERROR', 'Buy', ...]
    return classify_direction(df_name, mode='buy_sell')


def classify_long_short(df_name):
    # Expected output example: ['Long', 'Short', 'ERROR', 'Long', ...]
    return classify_direction(df_name, mode='long_short')

# Function Name: classify_call_put
## Classify each row as Call / Put / ERROR based on the identifier in the 7th field.
#
# Parameters
# - df_name: pandas.DataFrame or iterable of rows. Uses the 7th field
#   (index 6) and inspects its last character: 'P' -> Put, 'C' -> Call.
#
# Returns
# - list[str]: 'Put', 'Call', or 'ERROR' for invalid/missing values.
# e.g. classify_call_put(df_options), where df_options is a DataFrame of option rows.
# e.g. output: ['Call', 'Put', 'ERROR', 'Call', ...]

def classify_call_put(df_name):
    Call_Put_List = []
    for row in df_name.itertuples(index=False):
        if len(row) > 6:
            value = str(row[6]).strip()
            try:
                Indentifier = value[-1]  # Get the last character of the string
                if pd.isna(Indentifier):
                    Call_Put_List.append("ERROR")
                elif Indentifier == 'P':
                    Call_Put_List.append("Put")
                elif Indentifier == 'C':
                    Call_Put_List.append("Call")
                else:
                    Call_Put_List.append("ERROR")
            except ValueError:
                Call_Put_List.append("ERROR")
        else:
            Call_Put_List.append("ERROR")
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
with open(source_path, newline='', encoding='utf-8') as input_csv:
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
            'Else': 'df_else',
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
                error_count = (df_asset[derived_column] == 'ERROR').sum()
                if error_count:
                    print(f'{error_count} rows in "{asset_name}" had invalid or zero values for "{derived_column}" and were marked ERROR')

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

            # Write a final CSV for non-Else assets; keep Else available as df_else for backward compatibility
            if asset_name != 'Else':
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

