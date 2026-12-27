
import os
import re

import sqlglot
from sqlglot import exp
from google import genai


ALLOWED_TABLES = {"sales"}


def generate_sql(question: str):

    # 1. Validate user question before calling Gemini
    blocked_keywords = [
        "delete",
        "drop",
        "truncate",
        "update",
        "insert",
        "alter",
        "create",
        "remove",
        "erase",
        "destroy",
        "modify records"
    ]

    question_lower = question.lower()

    if any(word in question_lower for word in blocked_keywords):
        raise ValueError(
            "Unsafe request. Only read-only SELECT queries are allowed."
        )

    # 2. Connect to Gemini
    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    # 3. SQL generation prompt
    prompt = """
You are the SQL generation engine for EvidenceIQ.

Generate exactly one MySQL SELECT query.
Only use the sales table.

Table schema:
- sale_id INT
- department VARCHAR(100)
- product VARCHAR(100)
- amount DECIMAL(10,2)
- sale_date DATE

Rules:
1. Only SELECT queries are allowed.
2. Never generate INSERT, UPDATE, DELETE, DROP, ALTER or CREATE.
3. Do not access any other table.
4. Do not generate multiple SQL statements.
5. Add LIMIT 100 unless the query already has a LIMIT.
6. Return only SQL. No explanation or Markdown.

User question:
""" + question

    # 4. Generate SQL using Gemini
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    if not response.text:
        raise ValueError(
            "AI did not generate a valid SQL query."
        )

    raw_sql = response.text.strip()

    # 5. Reject unsafe AI responses
    if "Action not permitted" in raw_sql:
        raise ValueError(
            "Unsafe request. Only SELECT queries are allowed."
        )

    sql = raw_sql

    # Remove Markdown code formatting
    sql = re.sub(
        r"^```(?:sql)?\s*",
        "",
        sql,
        flags=re.IGNORECASE
    )

    sql = re.sub(r"\s*```$", "", sql)

    # 6. Parse and validate SQL
    try:
        statements = sqlglot.parse(
            sql,
            read="mysql"
        )
    except Exception:
        raise ValueError("Invalid SQL query generated.")

    if len(statements) != 1 or statements[0] is None:
        raise ValueError(
            "Only one SQL statement is allowed."
        )

    query = statements[0]

    # Only SELECT allowed
    if not isinstance(query, exp.Select):
        raise ValueError(
            "Only SELECT queries are allowed."
        )

    # Block joins and subqueries
    if query.find(exp.Join) or query.find(exp.Subquery):
        raise ValueError(
            "Joins and subqueries are not allowed."
        )

    # Block UNION and CTE
    if query.find(exp.Union) or query.find(exp.CTE):
        raise ValueError(
            "UNION and CTE queries are not allowed."
        )

    # 7. Validate table names
    tables = {
        table.name.lower()
        for table in query.find_all(exp.Table)
    }

    if not tables or not tables.issubset(ALLOWED_TABLES):
        raise ValueError(
            "Only the sales table can be accessed."
        )

    # 8. Add LIMIT if missing
    if not query.args.get("limit"):
        query = query.limit(100)

    # 9. Return validated MySQL query
    return query.sql(dialect="mysql")
