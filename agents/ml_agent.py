
from datetime import date

from config.ml_config import MAX_DATA_AGE_DAYS
from tools.ml_tools import (
    load_sales_data,
    prepare_total_daily_sales,
    forecast_random_forest,
)


def run_ml_agent(horizon=7):
    """
    Run the ML forecasting workflow.

    Refuse to generate a current forecast when the latest
    recorded sales date is too old.
    """
    if horizon < 1:
        raise ValueError("Forecast horizon must be at least 1.")

    # Step 1: Load and validate sales data
    df = load_sales_data()

    # Step 2: Aggregate sales by date
    daily_sales = prepare_total_daily_sales(df)

    if daily_sales.empty:
        return {
            "agent": "ML Agent",
            "model": "Random Forest",
            "status": "error",
            "message": "No sales data is available for forecasting.",
            "forecast": [],
        }

    # Step 3: Check the freshness of the data
    latest_date = daily_sales["date"].max().date()
    today = date.today()
    data_age_days = (today - latest_date).days

    if data_age_days < 0:
        return {
            "agent": "ML Agent",
            "model": "Random Forest",
            "status": "error",
            "latest_data_date": latest_date.isoformat(),
            "message": "The sales dataset contains future dates.",
            "forecast": [],
        }

    if data_age_days > MAX_DATA_AGE_DAYS:
        return {
            "agent": "ML Agent",
            "model": "Random Forest",
            "status": "stale_data",
            "latest_data_date": latest_date.isoformat(),
            "data_age_days": data_age_days,
            "forecast_horizon": horizon,
            "message": (
                "Forecast not generated because the latest sales "
                "data is too old. Refresh the dataset first."
            ),
            "forecast": [],
        }

    # Step 4: Generate forecasts only when data is fresh enough
    forecast = forecast_random_forest(
        daily_sales,
        horizon=horizon,
    )

    # Step 5: Convert dates to JSON-friendly strings
    forecast_records = forecast.copy()
    forecast_records["date"] = (
        forecast_records["date"].dt.strftime("%Y-%m-%d")
    )

    # Step 6: Return structured results
    return {
        "agent": "ML Agent",
        "model": "Random Forest",
        "status": "success",
        "latest_data_date": latest_date.isoformat(),
        "data_age_days": data_age_days,
        "forecast_horizon": horizon,
        "forecast": forecast_records.to_dict(orient="records"),
    }


if __name__ == "__main__":
    result = run_ml_agent()

    print(f"Agent: {result['agent']}")
    print(f"Model: {result['model']}")
    print(f"Status: {result['status']}")

    if "latest_data_date" in result:
        print(f"Latest sales date: {result['latest_data_date']}")

    if "data_age_days" in result:
        print(f"Data age: {result['data_age_days']} days")

    print("\nMessage:", result.get("message", "Forecast generated."))

    if result["forecast"]:
        print("\nForecast:")

        for row in result["forecast"]:
            print(
                f"{row['date']} "
                f"-> {row['predicted_units']} units"
            )
