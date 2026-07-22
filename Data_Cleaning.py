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

import csv
import pandas as pd

# Switch: when True, trim option code (column index 6) to the underlying asset code only.
# Option code format: "stock_code execute_date execute_price call_or_put"
# If False, keep the full option code string.
TRIM_OPTION_CODE = True

# *********PLEASE CHANGE THE SOURCE PATH TO YOUR OWN FILE PATH*********
source_path = "Y:\AM\Rayson & Donald\產品盡職調查評估\F5_Local_Trial.csv"
# Code for a pairing list of asset type and the corresponding classification function #
# Code to detect the current header name list and the corresponding column index #
# Code for header to be implement instead of pure number # (Task 1)
# Code for currently available asset type #

# Function Name: classify_buy_sell
## Classify each row as Buy / Sell / ERROR based on the 9th field.
#
# Parameters
# - df_name: pandas.DataFrame or similar iterable of rows. Each row is
#   expected to be indexable (via `itertuples`) and contain at least
#   the 9th field (index 8) which is parsed as a numeric value.
#
# Returns
# - list[str]: same length as number of rows in `df_name`, each entry
#   is one of: 'Buy' (positive), 'Sell' (negative), or 'ERROR'
#   (non-numeric, zero, or missing).
# e.g. classify_buy_sell(df_stocks), where df_stocks is a DataFrame containing stock data.
# e.g. output: ['Buy', 'Sell', 'ERROR', 'Buy', ...]

def classify_buy_sell(df_name):
    Buy_Sell_List = []
    for row in df_name.itertuples(index=False):
        if len(row) > 8:
            value = str(row[8]).strip()
            try:
                num = pd.to_numeric(value.replace(",", ""), errors='coerce')
                if pd.isna(num):
                    Buy_Sell_List.append("ERROR")
                elif num < 0:
                    Buy_Sell_List.append("Sell")
                elif num > 0:
                    Buy_Sell_List.append("Buy")
                else:
                    Buy_Sell_List.append("ERROR")
            except ValueError:
                Buy_Sell_List.append("ERROR")
        else:
            Buy_Sell_List.append("ERROR")
    return Buy_Sell_List

# Function Name: classify_long_short
## Classify each row as Long / Short / ERROR based on the 9th field.
#
# Parameters
# - df_name: pandas.DataFrame or similar iterable of rows. Expects the
#   9th field (index 8) to be numeric (or numeric-string). Non-numeric
#   or missing values are mapped to 'ERROR'.
#
# Returns
# - list[str]: values 'Long' (positive), 'Short' (negative), or 'ERROR'.
#
# e.g. classify_long_short(df_equity_index), where df_equity_index is a DataFrame of equity/index option rows.
# e.g. output:['Long', 'Short', 'ERROR', 'Long', ...]

def classify_long_short(df_name):
    Long_Short_List = []
    for row in df_name.itertuples(index=False):
        if len(row) > 8:
            value = str(row[8]).strip()
            try:
                num = pd.to_numeric(value.replace(",", ""), errors='coerce')
                if pd.isna(num):
                    Long_Short_List.append("ERROR")
                elif num < 0:
                    Long_Short_List.append("Short")
                elif num > 0:
                    Long_Short_List.append("Long")
                else:
                    Long_Short_List.append("ERROR")
            except ValueError:
                Long_Short_List.append("ERROR")
        else:
            Long_Short_List.append("ERROR")
    return Long_Short_List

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
        Filtered_Bonds = []
        Filtered_Equity_And_Index_Options = []
        Filtered_Forex = []
        Filtered_Futures = []
        Filtered_Options_Future_Style = []
        Filtered_Options_On_Futures = []
        Filtered_Stocks = []
        Filtered_Else = []
        for row in padded:
            if len(row) > 3 and str(row[3]).strip() == 'Bonds':
                Filtered_Bonds.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Equity and Index Options':
                Filtered_Equity_And_Index_Options.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Forex':
                Filtered_Forex.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Futures':
                Filtered_Futures.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Options (Future Style)':
                Filtered_Options_Future_Style.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Options On Futures':
                Filtered_Options_On_Futures.append(row)
            elif len(row) > 3 and str(row[3]).strip() == 'Stocks':
                Filtered_Stocks.append(row)
            else:
                Filtered_Else.append(row)
        
        print('Filtered bonds count:', len(Filtered_Bonds))
        print('Filtered equity and index options count:', len(Filtered_Equity_And_Index_Options))
        print('Filtered forex count:', len(Filtered_Forex))
        print('Filtered futures count:', len(Filtered_Futures))
        print('Filtered options (future style) count:', len(Filtered_Options_Future_Style))
        print('Filtered options on futures count:', len(Filtered_Options_On_Futures))
        print('Filtered stocks count:', len(Filtered_Stocks))
        print('Filtered else count:', len(Filtered_Else))

        if Filtered_Bonds:
            max_cols_bond = max(len(row) for row in Filtered_Bonds)
            padded_bond = [row + [''] * (max_cols_bond - len(row)) for row in Filtered_Bonds]
            df_bond = pd.DataFrame(padded_bond, columns=column_names[:max_cols_bond])
            df_bond['Long/Short'] = classify_long_short(df_bond)
            error_count = (df_bond['Long/Short'] == 'ERROR').sum()
            if error_count:
                print(f'{error_count} bond rows had invalid or zero values in column 9 and were marked ERROR')
            sort_columns = [symbol_col, 'Long/Short', time_col]
            df_sorted_bond = df_bond.sort_values(by=sort_columns, ascending=True)
            df_sorted_bond.to_csv('trial_filtered_bond.csv', index=False, header=True)
            print('Wrote filtered bond to trial_filtered_bond.csv')
            df_final_bond = df_sorted_bond.drop_duplicates(subset=[symbol_col, 'Long/Short'], keep='first', inplace=False)
            print(df_final_bond.head().to_string(index=False))
            df_final_bond.to_csv('final_bond.csv', index=False, header=True)

        if Filtered_Equity_And_Index_Options:
            max_cols_equity_index = max(len(row) for row in Filtered_Equity_And_Index_Options)
            padded_equity_index = [row + [''] * (max_cols_equity_index - len(row)) for row in Filtered_Equity_And_Index_Options]
            df_equity_index = pd.DataFrame(padded_equity_index, columns=column_names[:max_cols_equity_index])

            df_equity_index['Long/Short'] = classify_long_short(df_equity_index)
            df_equity_index['Call/Put'] = classify_call_put(df_equity_index)

            error_count_LS = (df_equity_index['Long/Short'] == 'ERROR').sum()
            error_count_CP = (df_equity_index['Call/Put'] == 'ERROR').sum()

            if error_count_LS:
                print(f'{error_count_LS} stock rows had invalid or zero values in column 9 and were marked ERROR')
            if error_count_CP:
                print(f'{error_count_CP} stock rows had invalid or zero values in column 10 and were marked ERROR')
            
            # Trim option code to stock only if requested
            if TRIM_OPTION_CODE and df_equity_index.shape[1] > 6:
                df_equity_index.iloc[:, 6] = df_equity_index.iloc[:, 6].astype(str).apply(lambda v: v.split()[0] if str(v).strip() else v)
            
            sort_columns = [symbol_col, 'Long/Short', 'Call/Put', time_col]
            df_sorted_equity_index = df_equity_index.sort_values(by=sort_columns, ascending=True)
            df_sorted_equity_index.to_csv('trial_filtered_equity_and_index_options.csv', index=False, header=True)
            print('Wrote filtered equity and index options to trial_filtered_equity_and_index_options.csv')
            df_final_equity_index = df_sorted_equity_index.drop_duplicates(subset=[symbol_col, 'Long/Short', 'Call/Put'], keep='first', inplace=False)
            print(df_final_equity_index.head().to_string(index=False))
            df_final_equity_index.to_csv('final_equity_and_index_options.csv', index=False, header=True)
        else:
            print('No rows found with "Equity and Index Options" in the fourth column.')

        if Filtered_Forex:
            max_cols_forex = max(len(row) for row in Filtered_Forex)
            padded_forex = [row + [''] * (max_cols_forex - len(row)) for row in Filtered_Forex]
            df_forex = pd.DataFrame(padded_forex, columns=column_names[:max_cols_forex])
            df_forex['Buy/Sell'] = classify_buy_sell(df_forex)
            error_count = (df_forex['Buy/Sell'] == 'ERROR').sum()
            if error_count:
                print(f'{error_count} stock rows had invalid or zero values in column 9 and were marked ERROR')
            sort_columns = [symbol_col, 'Buy/Sell', time_col]
            df_sorted_forex = df_forex.sort_values(by=sort_columns, ascending=True)
            df_sorted_forex.to_csv('trial_filtered_forex.csv', index=False, header=True)
            print('Wrote filtered forex to trial_filtered_forex.csv')
            df_final_forex = df_sorted_forex.drop_duplicates(subset=[symbol_col, 'Buy/Sell'], keep='first', inplace=False)
            print(df_final_forex.head().to_string(index=False))
            df_final_forex.to_csv('final_forex.csv', index=False, header=True)
        else:
            print('No rows found with "Forex" in the fourth column.')

        if Filtered_Futures:
            max_cols_futures = max(len(row) for row in Filtered_Futures)
            padded_futures = [row + [''] * (max_cols_futures - len(row)) for row in Filtered_Futures]
            df_futures = pd.DataFrame(padded_futures, columns=column_names[:max_cols_futures])
            df_futures['Long/Short'] = classify_long_short(df_futures)
            error_count = (df_futures['Long/Short'] == 'ERROR').sum()
            if error_count:
                print(f'{error_count} stock rows had invalid or zero values in column 9 and were marked ERROR')
            sort_columns = [symbol_col, 'Long/Short', time_col]
            df_sorted_futures = df_futures.sort_values(by=sort_columns, ascending=True)
            df_sorted_futures.to_csv('trial_filtered_futures.csv', index=False, header=True)
            print('Wrote filtered futures to trial_filtered_futures.csv')
            df_final_futures = df_sorted_futures.drop_duplicates(subset=[symbol_col, 'Long/Short'], keep='first', inplace=False)
            print(df_final_futures.head().to_string(index=False))
            df_final_futures.to_csv('final_futures.csv', index=False, header=True)
        else:
            print('No rows found with "Futures" in the fourth column.')

        if Filtered_Options_Future_Style:
            max_cols_options_future = max(len(row) for row in Filtered_Options_Future_Style)
            padded_options_future = [row + [''] * (max_cols_options_future - len(row)) for row in Filtered_Options_Future_Style]
            df_options_future = pd.DataFrame(padded_options_future, columns=column_names[:max_cols_options_future])

            df_options_future['Long/Short'] = classify_long_short(df_options_future)
            df_options_future['Call/Put'] = classify_call_put(df_options_future)
            error_count_LS = (df_options_future['Long/Short'] == 'ERROR').sum()
            error_count_CP = (df_options_future['Call/Put'] == 'ERROR').sum()
            if error_count_LS:
                print(f'{error_count_LS} stock rows had invalid or zero values in column 9 and were marked ERROR')
            if error_count_CP:
                print(f'{error_count_CP} stock rows had invalid or zero values in column 10 and were marked ERROR')

            # Trim option code to stock only if requested
            if TRIM_OPTION_CODE and df_options_future.shape[1] > 6:
                df_options_future.iloc[:, 6] = df_options_future.iloc[:, 6].astype(str).apply(lambda v: v.split()[0] if str(v).strip() else v)

            sort_columns = [symbol_col, 'Long/Short', 'Call/Put', time_col]
            df_sorted_options_future = df_options_future.sort_values(by=sort_columns, ascending=True)
            df_sorted_options_future.to_csv('trial_filtered_options_future_style.csv', index=False, header=True)
            print('Wrote filtered options (future style) to trial_filtered_options_future_style.csv')
            df_final_options_future = df_sorted_options_future.drop_duplicates(subset=[symbol_col, 'Long/Short', 'Call/Put'], keep='first', inplace=False)
            print(df_final_options_future.head().to_string(index=False))
            df_final_options_future.to_csv('final_options_future_style.csv', index=False, header=True)
        else:
            print('No rows found with "Options (Future Style)" in the fourth column.')

        if Filtered_Options_On_Futures:
            max_cols_options_on_futures = max(len(row) for row in Filtered_Options_On_Futures)
            padded_options_on_futures = [row + [''] * (max_cols_options_on_futures - len(row)) for row in Filtered_Options_On_Futures]
            df_options_on_futures = pd.DataFrame(padded_options_on_futures, columns=column_names[:max_cols_options_on_futures])

            df_options_on_futures['Long/Short'] = classify_long_short(df_options_on_futures)
            df_options_on_futures['Call/Put'] = classify_call_put(df_options_on_futures)

            error_count_LS = (df_options_on_futures['Long/Short'] == 'ERROR').sum()
            error_count_CP = (df_options_on_futures['Call/Put'] == 'ERROR').sum()

            if error_count_LS:
                print(f'{error_count_LS} stock rows had invalid or zero values in column 9 and were marked ERROR')
            if error_count_CP:
                print(f'{error_count_CP} stock rows had invalid or zero values in column 10 and were marked ERROR')
            
            # Trim option code to stock only if requested
            if TRIM_OPTION_CODE and df_options_on_futures.shape[1] > 6:
                df_options_on_futures.iloc[:, 6] = df_options_on_futures.iloc[:, 6].astype(str).apply(lambda v: v.split()[0] if str(v).strip() else v)

            sort_columns = [symbol_col, 'Long/Short', 'Call/Put', time_col]
            df_sorted_options_on_futures = df_options_on_futures.sort_values(by=sort_columns, ascending=True)
            df_sorted_options_on_futures.to_csv('trial_filtered_options_on_futures.csv', index=False, header=True)
            print('Wrote filtered options on futures to trial_filtered_options_on_futures.csv')
            df_final_options_on_futures = df_sorted_options_on_futures.drop_duplicates(subset=[symbol_col, 'Long/Short', 'Call/Put'], keep='first', inplace=False)
            print(df_final_options_on_futures.head().to_string(index=False))
            df_final_options_on_futures.to_csv('final_options_on_futures.csv', index=False, header=True)
        else:
            print('No rows found with "Options On Futures" in the fourth column.')

        if Filtered_Stocks:
            max_cols_stocks = max(len(row) for row in Filtered_Stocks)
            padded_stocks = [row + [''] * (max_cols_stocks - len(row)) for row in Filtered_Stocks]
            df_stocks = pd.DataFrame(padded_stocks, columns=column_names[:max_cols_stocks])

            df_stocks['Buy/Sell'] = classify_buy_sell(df_stocks)
            error_count = (df_stocks['Buy/Sell'] == 'ERROR').sum()
            if error_count:
                print(f'{error_count} stock rows had invalid or zero values in column 9 and were marked ERROR')

            sort_columns = [symbol_col, 'Buy/Sell', time_col]
            df_sorted_stocks = df_stocks.sort_values(by=sort_columns, ascending=True)
            df_sorted_stocks.to_csv('trial_filtered_stocks.csv', index=False, header=True)
            print('Wrote filtered stocks to trial_filtered_stocks.csv')
            df_final_stocks = df_sorted_stocks.drop_duplicates(subset=[symbol_col, 'Buy/Sell'], keep='first', inplace=False)
            print(df_final_stocks.head().to_string(index=False))
            df_final_stocks.to_csv('final_stocks.csv', index=False, header=True)
        else:
            print('No rows found with "Stocks" in the fourth column.')

        if Filtered_Else:
            max_cols_else = max(len(row) for row in Filtered_Else)
            padded_else = [row + [''] * (max_cols_else - len(row)) for row in Filtered_Else]
            df_else = pd.DataFrame(padded_else, columns=column_names[:max_cols_else])
            print(df_else.head().to_string(index=False))
            df_else.to_csv('trial_filtered_else.csv', index=False, header=True)
            print('Wrote filtered else to trial_filtered_else.csv')
        else:
            print('No rows found with unrecognized asset types in the fourth column.')
            
else:
    print('No rows found with "Order" in the third column.')

