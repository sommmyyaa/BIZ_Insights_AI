
import pandas as pd


def profile_data(df: pd.DataFrame):
    """
    Analyze uploaded retail data and return
    its basic structural information.
    """

    if df is None or df.empty:
        return {
            "status": "error",
            "message": "No data available for profiling."
        }

    profile = {}

    for column in df.columns:
        profile[column] = {
            "data_type": str(df[column].dtype),
            "missing_values": int(df[column].isna().sum()),
            "unique_values": int(df[column].nunique()),
            "sample_values": (
                df[column]
                .dropna()
                .head(5)
                .tolist()
            )
        }

    return {
        "status": "success",
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "columns": profile
    }
