
from pathlib import Path

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Dataset configuration
DATA_PATH = PROJECT_ROOT / "data" / "sales.csv"

# Forecasting configuration
DATE_COLUMN = "date"
TARGET_COLUMN = "units_sold"

# Grouping columns
GROUP_COLUMNS = ["product_id", "region"]

# Number of days to forecast
FORECAST_HORIZON = 7

# Train/test split
TEST_SIZE = 0.2
MAX_DATA_AGE_DAYS = 30