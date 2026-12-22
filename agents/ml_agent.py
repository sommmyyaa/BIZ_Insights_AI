
from tools.ml_tools import (
    load_sales_from_database,
    prepare_total_daily_sales,
    evaluate_baseline,
    evaluate_random_forest,
    forecast_baseline,
    forecast_random_forest,
)


def run_ml_agent(horizon=7):
    """
    Run the ML forecasting workflow.

    Loads sales data, evaluates forecasting models,
    selects the model with lower MAE, and generates
    future sales predictions.
    """

    try:
        # Step 1: Load sales data from DuckDB
        df = load_sales_from_database()

        # Step 2: Prepare total daily sales
        daily_sales = prepare_total_daily_sales(df)

        # Step 3: Evaluate both models
        baseline_mae, _ = evaluate_baseline(daily_sales)
        rf_mae, _ = evaluate_random_forest(daily_sales)

        # Step 4: Select the model with lower MAE
        if rf_mae < baseline_mae:
            selected_model = "Random Forest"

            forecast = forecast_random_forest(
                daily_sales,
                horizon=horizon,
            )
        else:
            selected_model = "Baseline"

            forecast = forecast_baseline(
                daily_sales,
                horizon=horizon,
            )

        # Step 5: Return structured results
        return {
    "status": "success",
    "agent": "ML Prediction Agent",
    "selected_model": selected_model,
    "baseline_mae": float(round(baseline_mae, 2)),
    "random_forest_mae": float(round(rf_mae, 2)),
    "forecast": [
        {
            "date": row["date"].strftime("%Y-%m-%d"),
            "predicted_units": float(row["predicted_units"]),
        }
        for row in forecast.to_dict(orient="records")
    ],
}

    except Exception as e:
        return {
            "status": "error",
            "agent": "ML Prediction Agent",
            "message": str(e),
        }
