
from typing import TypedDict, Any

from langgraph.graph import StateGraph, START, END

from agents.sql_agent import run_sql_agent
from agents.visualization_agent import run_visualization_agent
from agents.ml_agent import run_ml_agent


class AgentState(TypedDict, total=False):
    question: str
    selected_agent: str
    result: Any
    error: str


def route_question(state: AgentState) -> str:
    """Choose an agent based on the user's question."""
    question = state["question"].lower()

    visualization_keywords = (
        "chart", "graph", "plot", "visualization",
        "visualize", "show me"
    )

    ml_keywords = (
        "forecast", "predict", "prediction",
        "future sales", "demand prediction"
    )

    if any(word in question for word in ml_keywords):
        return "ml"

    if any(word in question for word in visualization_keywords):
        return "visualization"

    return "sql"


def sql_node(state: AgentState) -> dict:
    result = run_sql_agent(state["question"])
    return {
        "selected_agent": "SQL Agent",
        "result": result,
    }


def visualization_node(state: AgentState) -> dict:
    result = run_visualization_agent(state["question"])
    return {
        "selected_agent": "Visualization Agent",
        "result": result,
    }


def ml_node(state: AgentState) -> dict:
    question = state["question"].lower()

    # Use 7 days by default; allow a simple 30-day request.
    horizon = 30 if "30 day" in question or "30-day" in question else 7

    result = run_ml_agent(horizon=horizon)

    return {
        "selected_agent": "ML Agent",
        "result": result,
    }


def build_graph():
    """Build and compile the multi-agent LangGraph workflow."""
    graph = StateGraph(AgentState)

    graph.add_node("sql", sql_node)
    graph.add_node("visualization", visualization_node)
    graph.add_node("ml", ml_node)

    graph.add_conditional_edges(
        START,
        route_question,
        {
            "sql": "sql",
            "visualization": "visualization",
            "ml": "ml",
        },
    )

    graph.add_edge("sql", END)
    graph.add_edge("visualization", END)
    graph.add_edge("ml", END)

    return graph.compile()


def run_orchestrator(question: str) -> AgentState:
    """Run the workflow for a user question."""
    app = build_graph()
    return app.invoke({"question": question})


if __name__ == "__main__":
    question = input("Ask your retail business question: ")

    try:
        output = run_orchestrator(question)

        print("\nSelected agent:", output["selected_agent"])
        print("\nResult:")
        print(output["result"])

    except Exception as exc:
        print(f"\nWorkflow failed: {exc}")
