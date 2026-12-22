
import pandas as pd
from pathlib import Path


def load_file(file):
    """
    Load CSV or Excel file into a Pandas DataFrame.
    Supports file paths and Streamlit UploadedFile objects.
    """

    try:
        filename = (
            file.name if hasattr(file, "name")
            else Path(file).name
        )

        extension = Path(filename).suffix.lower()

        # Reset uploaded file pointer
        if hasattr(file, "seek"):
            file.seek(0)

        if extension == ".csv":
            df = pd.read_csv(file)

        elif extension in [".xlsx", ".xls"]:
            df = pd.read_excel(file)

        else:
            raise ValueError(
                "Unsupported file format. Upload CSV or Excel."
            )

        if df.empty:
            raise ValueError("Uploaded file is empty.")

        # Remove unnecessary spaces from column names
        df.columns = df.columns.astype(str).str.strip()

        return {
            "status": "success",
            "filename": filename,
            "data": df,
            "rows": len(df),
            "columns": df.columns.tolist()
        }

    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
