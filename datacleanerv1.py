import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

WINDOW = 30       # Days in the rolling baseline
MIN_PERIODS = 20  # Min valid days needed in a window, so a few missing days don't blank the whole month
P_EXTREME = 0.01  # Share of days flagged as extreme
MAX_GAP = 3       # Gaps of 1 to MAX_GAP days between extreme days count as "short" (tested vs independence)


# Locate data + only have csv files
folder = Path("~/Desktop/weatherproject/heathrowdata").expanduser()
files = sorted(folder.glob("*.csv"))
if not files:
    raise FileNotFoundError(f"No CSV files found in {folder}")


def load_year(path):
    """
    Function takes csv files, removes the not needed information,
    returns clean sets of data needed for the task
    """
    # Remove the first 93 rows and last 1 - not data, engine='python' -> skipfooter is not supported by pandas
    weather = pd.read_csv(path, skiprows=93, skipfooter=1, engine='python')
    # Change the timing to the specific pd datetime var
    weather.ob_end_time = pd.to_datetime(weather.ob_end_time)
    # Keep hour count as dataset warns sometimes there's 24 hr viewing points
    return weather[['ob_end_time', 'ob_hour_count', 'max_air_temp', 'min_air_temp']]


def fill_missing_dates(table):
    """
    Function checks for missing dates, then fills them out
     -> build expected calendar, check against what's missing, print how many are missing,
        return the correctly indexed dataframe with null values in missing dates
    """
    full_calendar = pd.date_range(start=table.index.min(), end=table.index.max(), freq='D')
    missing = full_calendar.difference(table.index)
    print(f"\nYour table had {len(missing)} missing dates.")
    return table.reindex(full_calendar)

def main():

    # list contains annual data from each file
    frames = []
    for f in files:
        frames.append(load_year(f))
    # compiles the annual data into 1 table
    obs = pd.concat(frames, ignore_index=True)
    # Data-sanity check
    counts = obs.ob_hour_count.value_counts()
    for hours, n in counts.items():
        print(f"\nThere are {n} rows that cover {hours}-hour periods.")

    # Data-dupe check: exact duplicate rows are safe to drop
    exact = obs.duplicated().sum()
    obs = obs.drop_duplicates()
    print(f"Dropped {exact} exact duplicate rows.")
    # Same timestamp & length but different values = a real conflict, so report
    conflicts = obs.duplicated(subset=['ob_end_time', 'ob_hour_count']).sum()
    print(f"{conflicts} rows share a timestamp and period length but have different values.")


    # Group the max / min temp for a 24hr period
    obs['date'] = obs.ob_end_time.dt.normalize()
    daily = obs.groupby("date").agg({"max_air_temp": "max", "min_air_temp": "min"})
    # Make sure there's no missing dates
    daily = fill_missing_dates(daily)


    # ********************************
    # Stats Analysis
    # ********************************


    tmax = daily.max_air_temp
    rolling_mean = tmax.rolling(WINDOW, min_periods=MIN_PERIODS).mean().shift(1)
    rolling_std = tmax.rolling(WINDOW, min_periods=MIN_PERIODS).std().shift(1)
    daily['z'] = (tmax - rolling_mean) / rolling_std
    # ** a 30-day rolling mean lags between seasons, so spring is biased toward warm and autumn toward cold

    # Z value of the 99th percentile
    cutoff = daily.z.abs().quantile(1 - P_EXTREME)
    extreme = daily[daily.z.abs() > cutoff]
    print(f'\nThe cutoff z-value is {cutoff:.2f}. ({(1 - P_EXTREME) * 100:.0f}th percentile)')

    # Prints the count for how many extreme days are 1 to MAX_GAP days apart vs the expected amount via geometric distrib
    gaps = extreme.index.to_series().diff().dt.days
    gaps = gaps.dropna().astype(int)
    expected_short = (len(gaps)) * (1 - (1 - P_EXTREME) ** MAX_GAP)
    print(f"Gaps of 1-{MAX_GAP} days between extreme days: {(gaps <= MAX_GAP).sum()}, where the expected was {expected_short:.1f}, if extreme days were assumed to be independent.")
    # Prints total number of outliers
    print(f'There are {len(extreme.index)} outliers across the whole dataset, represented by red dots on the graph.')

    apr_oct_outliers = extreme.index.month.isin([4, 10]).sum()
    print(f'There were {apr_oct_outliers} extreme data points in April.')

    # Plots graph with red dot extremes
    first_year, last_year = daily.index.year.min(), daily.index.year.max()
    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(daily.index, daily['max_air_temp'], color='grey', linewidth=0.5)
    ax.scatter(extreme.index, extreme['max_air_temp'], color='red', s=15, zorder=3)
    ax.set_ylabel('Max Air Temperature, Degrees Celsius')
    ax.set_title(f'Heathrow Weather Station Outliers {first_year}-{last_year}, |z| > {cutoff:.2f} ')
    plt.show()

if __name__ == '__main__':
    main()
