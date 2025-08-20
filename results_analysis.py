import pandas as pd

summary = pd.read_csv('watchlist_results/services_summary.csv')
print(summary)

details = pd.read_csv('watchlist_results/services_detailed.csv')
print(details)