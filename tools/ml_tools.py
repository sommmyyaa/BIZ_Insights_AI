
import pandas as pd
from tools.sql_tools import con

from config.ml_config import (
    DATA_PATH,
    DATE_COLUMN,
    TARGET_COLUMN,
    GROUP_COLUMNS,
)


def load_sales_data():
    """Load and validate the sales dataset."""

    # Load CSV
    df = pd.read_csv(DATA_PATH)

    # Check required columns
    required_columns = [
        DATE_COLUMN,
        TARGET_COLUMN,
        *GROUP_COLUMNS,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Convert date column to datetime
    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN],
        errors="coerce",
    )

    # Convert target column to numeric
    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce",
    )

    # Remove rows with invalid dates or target values
    df = df.dropna(
        subset=[DATE_COLUMN, TARGET_COLUMN]
    ).copy()

    # Sort data chronologically
    df = df.sort_values(DATE_COLUMN).reset_index(drop=True)

    return df

def prepare_daily_demand(df):
    """Aggregate sales into daily product-region demand."""

    daily_data = (
        df.groupby(
            [DATE_COLUMN, *GROUP_COLUMNS],
            as_index=False
        )[TARGET_COLUMN]
        .sum()
        .sort_values(
            [*GROUP_COLUMNS, DATE_COLUMN]
        )
        .reset_index(drop=True)
    )

    return daily_data

def inspect_demand_history(daily_data):
    """Summarize available history for each product-region pair."""

    summary = (
        daily_data.groupby(GROUP_COLUMNS)
        .agg(
            observations=(TARGET_COLUMN, "size"),
            first_date=(DATE_COLUMN, "min"),
            last_date=(DATE_COLUMN, "max"),
            total_units=(TARGET_COLUMN, "sum"),
        )
        .reset_index()
        .sort_values("observations")
    )

    return summary

def prepare_total_daily_sales(df):
    """Aggregate all products and regions by date."""

    daily_sales = (
        df.groupby(DATE_COLUMN, as_index=False)[TARGET_COLUMN]
        .sum()
        .sort_values(DATE_COLUMN)
        .reset_index(drop=True)
    )

    return daily_sales

def inspect_missing_dates(daily_sales):
    """Find calendar dates absent from the daily sales data."""

    all_dates = pd.date_range(
        start=daily_sales[DATE_COLUMN].min(),
        end=daily_sales[DATE_COLUMN].max(),
        freq="D",
    )

    recorded_dates = pd.DatetimeIndex(
        daily_sales[DATE_COLUMN]
    )

    missing_dates = all_dates.difference(recorded_dates)

    return missing_dates
def forecast_baseline(daily_sales, horizon=7):
    """Forecast future daily sales using the latest 7 recorded values."""
    if daily_sales.empty:
        raise ValueError("Daily sales data is empty.")

    recent_sales = daily_sales["units_sold"].tail(7)

    average_sales = recent_sales.mean()

    last_date = daily_sales["date"].max()

    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=horizon,
        freq="D",
    )

    forecast = pd.DataFrame({
        "date": future_dates,
        "predicted_units": [round(average_sales, 2)] * horizon,
    })

    return forecast
def calculate_mae(actual, predicted):
    """Calculate Mean Absolute Error."""
    if len(actual) != len(predicted):
        raise ValueError(
            "Actual and predicted values must have equal lengths."
        )

    if len(actual) == 0:
        raise ValueError("Cannot calculate MAE on empty data.")

    errors = [
        abs(a - p)
        for a, p in zip(actual, predicted)
    ]

    return sum(errors) / len(errors)


def evaluate_baseline(daily_sales, test_size=0.2):
    """Evaluate moving-average baseline on the same split as Random Forest."""

    if len(daily_sales) < 20:
        raise ValueError("Not enough observations for evaluation.")

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    data = daily_sales.sort_values("date").copy()

    # Match the Random Forest dataset by removing the first 7 rows.
    for lag in range(1, 8):
        data[f"lag_{lag}"] = data["units_sold"].shift(lag)

    data = data.dropna().reset_index(drop=True)

    split_index = int(len(data) * (1 - test_size))

    actual = data["units_sold"].iloc[split_index:].to_list()
    test_dates = data["date"].iloc[split_index:].to_list()

    predictions = []

    # Use the previous 7 actual observations.
    original_values = daily_sales.sort_values("date")["units_sold"].to_list()

    for i in range(7 + split_index, len(original_values)):
        recent_values = original_values[i - 7:i]
        predictions.append(sum(recent_values) / 7)

    mae = sum(
        abs(a - p) for a, p in zip(actual, predictions)
    ) / len(actual)

    results = pd.DataFrame({
        "date": test_dates,
        "actual_units": actual,
        "predicted_units": [
            round(p, 2) for p in predictions
        ],
    })

    return mae, results

def evaluate_random_forest(daily_sales, test_size=0.2):
    """Train and evaluate a Random Forest using lagged sales features."""
    from sklearn.ensemble import RandomForestRegressor

    if len(daily_sales) < 20:
        raise ValueError("Not enough observations for evaluation.")

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    # Keep observations in chronological order.
    data = daily_sales.sort_values("date").copy()

    # Create features using only previous recorded sales observations.
    for lag in range(1, 8):
        data[f"lag_{lag}"] = data["units_sold"].shift(lag)

    # Remove rows that do not have all 7 previous observations.
    data = data.dropna().reset_index(drop=True)

    feature_columns = [f"lag_{lag}" for lag in range(1, 8)]

    X = data[feature_columns]
    y = data["units_sold"]

    # Chronological split: earlier rows train, later rows test.
    split_index = int(len(data) * (1 - test_size))

    X_train = X.iloc[:split_index]
    X_test = X.iloc[split_index:]

    y_train = y.iloc[:split_index]
    y_test = y.iloc[split_index:]

    test_dates = data["date"].iloc[split_index:]

    # Train the Random Forest model.
    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=5,
        random_state=42,
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    # Calculate MAE without requiring another library function.
    absolute_errors = [
        abs(actual - predicted)
        for actual, predicted in zip(y_test, predictions)
    ]

    mae = sum(absolute_errors) / len(absolute_errors)

    results = pd.DataFrame({
        "date": test_dates.to_list(),
        "actual_units": y_test.to_list(),
        "predicted_units": [
            round(float(p), 2) for p in predictions
        ],
    })

    return mae, results

def forecast_random_forest(daily_sales, horizon=7):
    """Train a Random Forest and forecast future recorded-sales observations."""
    from sklearn.ensemble import RandomForestRegressor

    if len(daily_sales) < 20:
        raise ValueError("Not enough observations to train the model.")

    if horizon < 1:
        raise ValueError("horizon must be at least 1.")

    data = daily_sales.sort_values("date").copy()
    values = data["units_sold"].to_list()

    # Create features from the previous 7 recorded observations.
    for lag in range(1, 8):
        data[f"lag_{lag}"] = data["units_sold"].shift(lag)

    data = data.dropna().reset_index(drop=True)

    feature_columns = [f"lag_{lag}" for lag in range(1, 8)]

    X = data[feature_columns]
    y = data["units_sold"]

    model = RandomForestRegressor(
        n_estimators=200,
        max_depth=5,
        random_state=42,
    )

    model.fit(X, y)

    # Start with the latest 7 recorded observations.
    history = values[-7:]
    last_date = data["date"].max()
    future_dates = pd.date_range(
        start=last_date + pd.Timedelta(days=1),
        periods=horizon,
        freq="D",
    )

    predictions = []

    # Predict one day at a time, feeding each prediction into the next step.
    for _ in range(horizon):
        features = pd.DataFrame(
            [{f"lag_{lag}": history[-lag] for lag in range(1, 8)}]
        )

        prediction = float(model.predict(features)[0])
        prediction = max(0.0, prediction)

        predictions.append(round(prediction, 2))
        history.append(prediction)

    forecast = pd.DataFrame({
        "date": future_dates,
        "predicted_units": predictions,
    })

    return forecast
def load_sales_from_database():
    """Load sales data from the registered DuckDB sales table."""

    try:
        df = con.execute(
            "SELECT * FROM sales"
        ).df()

    except Exception as e:
        raise ValueError(
            f"Unable to load sales data from DuckDB: {e}"
        )

    if df.empty:
        raise ValueError("Sales table is empty.")

    required_columns = [
        DATE_COLUMN,
        TARGET_COLUMN,
        *GROUP_COLUMNS,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df[DATE_COLUMN] = pd.to_datetime(
        df[DATE_COLUMN],
        errors="coerce",
    )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce",
    )

    df = df.dropna(
        subset=[DATE_COLUMN, TARGET_COLUMN]
    ).copy()

    df = df.sort_values(
        DATE_COLUMN
    ).reset_index(drop=True)

    return df