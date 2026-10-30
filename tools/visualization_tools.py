import matplotlib.pyplot as plt


def create_chart(data, x_column, y_column, chart_type="bar"):
    """
    Create a chart from a pandas DataFrame.

    Parameters:
        data: Pandas DataFrame containing the data
        x_column: Column for the X-axis
        y_column: Column for the Y-axis
        chart_type: Type of chart (bar, line, pie)
    """

    if chart_type == "bar":
        plt.bar(data[x_column], data[y_column])

    elif chart_type == "line":
        plt.plot(data[x_column], data[y_column])

    elif chart_type == "pie":
        plt.pie(
            data[y_column],
            labels=data[x_column],
            autopct="%1.1f%%"
        )

    else:
        raise ValueError(f"Unsupported chart type: {chart_type}")

    plt.xlabel(x_column)
    plt.ylabel(y_column)
    plt.title(f"{y_column} by {x_column}")

    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()