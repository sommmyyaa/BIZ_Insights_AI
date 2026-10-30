
from dotenv import load_dotenv
from langchain_groq import ChatGroq

from tools.sql_tools import get_schema, run_sql


load_dotenv()


def run_sql_agent(question: str) -> dict:
    """Answer a retail business question using DuckDB and an LLM."""

    model = ChatGroq(model="openai/gpt-oss-120b")
    schema = get_schema()

    # Step 1: Generate SQL from the user's question.
    sql_prompt = f"""
You are a DuckDB SQL expert.

Database schema:
{schema}

User question:
{question}

Return ONLY one read-only SQL query.
Use only tables and columns present in the schema.
Do not include explanations or markdown.
"""

    response = model.invoke(sql_prompt)
    sql_query = response.content.strip()

    # Remove markdown code fences, if present.
    if sql_query.startswith("```"):
        sql_query = sql_query.replace("```sql", "")
        sql_query = sql_query.replace("```", "").strip()

    # Basic safety check for this read-only analytics agent.
    normalized_sql = sql_query.lstrip().upper()

    if not normalized_sql.startswith(("SELECT", "WITH")):
        raise ValueError("Only read-only SELECT queries are allowed.")

    if ";" in sql_query.rstrip().rstrip(";"):
        raise ValueError("Multiple SQL statements are not allowed.")

    # Step 2: Execute the generated query.
    result = run_sql(sql_query)

    if isinstance(result, str):
        return {
            "agent": "SQL Agent",
            "status": "error",
            "question": question,
            "sql": sql_query,
            "answer": result,
        }

    # Step 3: Explain the result in business language.
    answer_prompt = f"""
You are a retail business data assistant.

User question:
{question}

SQL query:
{sql_query}

Query result:
{result}

Answer clearly and concisely using only the supplied result.
Do not invent facts.
"""

    final_response = model.invoke(answer_prompt)

    return {
        "agent": "SQL Agent",
        "status": "success",
        "question": question,
        "sql": sql_query,
        "data": result,
        "answer": final_response.content,
    }


if __name__ == "__main__":
    user_question = input("Ask your retail business question: ")

    output = run_sql_agent(user_question)

    print("\nStatus:", output["status"])

    if "sql" in output:
        print("\nGenerated SQL:")
        print(output["sql"])

    print("\nAnswer:")
    print(output["answer"])
