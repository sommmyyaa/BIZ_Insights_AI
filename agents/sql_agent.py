from pathlib import Path
import sys

# Add project root to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(PROJECT_ROOT))

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from tools.sql_tools import get_schema, run_sql

load_dotenv()

# Create Groq model
model = ChatGroq(model="openai/gpt-oss-120b")

# Get database schema
schema = get_schema()

# User's question
question = input("Ask your retail business question: ")

# --------------------------------------------------
# STEP 1: Generate SQL
# --------------------------------------------------

sql_prompt = f"""
You are a SQL expert.

You are working with a DuckDB database.

Here is the database schema:

{schema}

Convert the user's question into a DuckDB SQL query.

User question:
{question}

Return ONLY the SQL query.
Do not include explanations.
"""

response = model.invoke(sql_prompt)

print("Generated SQL:")
print(response.content)


# --------------------------------------------------
# STEP 2: Clean the generated SQL
# --------------------------------------------------

sql_query = response.content.strip()

if sql_query.startswith("```"):
    sql_query = sql_query.replace("```sql", "")
    sql_query = sql_query.replace("```", "")

sql_query = sql_query.strip()


# --------------------------------------------------
# STEP 3: Execute SQL
# --------------------------------------------------

result = run_sql(sql_query)

print("\nQuery Result:")
print(result)


# --------------------------------------------------
# STEP 4: Generate final business answer
# --------------------------------------------------

answer_prompt = f"""
You are a business data assistant.

User question:
{question}

SQL query:
{sql_query}

Database result:
{result}

Answer the user's question clearly and concisely using the database result.

Do not mention SQL unless necessary.
Do not make up any information.
"""

final_response = model.invoke(answer_prompt)

print("\nFinal Answer:")
print(final_response.content)
