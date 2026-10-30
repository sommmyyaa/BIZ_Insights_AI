
from dotenv import load_dotenv
from langchain_groq import ChatGroq

from tools.sql_tools import get_schema, run_sql
from tools.visualization_tools import create_chart


load_dotenv()


def run_visualization_agent(question: str) -> dict:
    """Generate a chart based on the user's retail analytics question."""

    model = ChatGroq(model="openai/gpt-oss-120b")
    schema = get_schema()

    prompt = f"""
You are a retail data visualization expert.

Database schema:
{schema}

User request:
{question}

For this version, use the sales table only.

Choose:
1. An X-axis column
2. A numeric Y-axis column
3. A chart type: bar, line, or pie

Allowed X-axis columns:
date, region, product_id, product_name, category

Allowed numeric Y-axis columns:
units_sold, unit_price, revenue

Return exactly these three lines:
x_column: <column name>
y_column: <column name>
chart_type: <bar/line/pie>

Do not include explanations or markdown.
"""

    response = model.invoke(prompt)
    decision = response.content.strip()

    # Parse the model's response.
    config = {}

    for line in decision.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            config[key.strip().lower()] = value.strip().lower()

    x_column = config.get("x_column")
    y_column = config.get("y_column")
    chart_type = config.get("chart_type")

    # Validate column names before using them in SQL.
    allowed_x_columns = {
        "date", "region", "product_id", "product_name", "category"
    }
    allowed_y_columns = {"units_sold", "unit_price", "revenue"}
    allowed_chart_types = {"bar", "line", "pie"}

    if x_column not in allowed_x_columns:
        raise ValueError(f"Invalid X-axis column: {x_column}")

    if y_column not in allowed_y_columns:
        raise ValueError(f"Invalid Y-axis column: {y_column}")

    if chart_type not in allowed_chart_types:
        raise ValueError(f"Invalid chart type: {chart_type}")

    # Retrieve aggregated data from DuckDB.
    query = f"""
    SELECT
        {x_column},
        SUM({y_column}) AS {y_column}
    FROM sales
    GROUP BY {x_column}
    ORDER BY {x_column}
    """

    data = run_sql(query)

    if isinstance(data, str):
        return {
            "agent": "Visualization Agent",
            "status": "error",
            "question": question,
            "answer": data,
        }

    # Create the chart.
    create_chart(
        data,
        x_column=x_column,
        y_column=y_column,
        chart_type=chart_type,
    )

    return {
        "agent": "Visualization Agent",
        "status": "success",
        "question": question,
        "x_column": x_column,
        "y_column": y_column,
        "chart_type": chart_type,
        "data": data.to_dict(orient="records"),
        "answer": "Visualization created successfully.",
    }


if __name__ == "__main__":
    user_question = input("Ask for a retail visualization: ")
    result = run_visualization_agent(user_question)

    print("\nAgent result:")
    print(result)
