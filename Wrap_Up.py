# Wrap up everything, delete unwanted columns, and correct entries.

import pandas as pd

TEST_FILES = {
    'test_forex.csv', 
    'test_futures.csv', 
    'test_stocks.csv', 
    'test_equity_index.csv', 
    'test_options_on_futures.csv', 
    'test_options_future.csv', 
    'test_others.csv'
}

for i in TEST_FILES:
    df = pd.read_csv(i)
    if "Currency" in df.columns:
        df = df.drop(columns=['Currency'])
    df.to_csv(i)