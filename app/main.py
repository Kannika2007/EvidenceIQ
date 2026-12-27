
import os
import pymysql
from fastapi.responses import FileResponse
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from app.rag import search_policy, generate_policy_answer
from fastapi import FastAPI, HTTPException
from app.sql_agent import generate_sql
from app.rag import search_policy
from app.rules_engine import check_refund_compliance
from app.evidence_verifier import verify_policy_evidence
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv(
    os.path.join(BASE_DIR, ".env"),
    override=True
)
print(
    "Gemini API key loaded:",
    bool(os.getenv("GEMINI_API_KEY"))
)

app = FastAPI(
    title="EvidenceIQ",
    description="Trustworthy Hybrid AI System",
    version="1.0.0"
)

def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )

@app.get("/")
def home():
    return FileResponse(
        Path(__file__).parent / "index.html"
    )
@app.get("/sales")
def get_sales():
    connection = get_db_connection()

    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT * FROM sales")
            results = cursor.fetchall()

        return {"sales": results}

    finally:
        connection.close()

@app.get("/analytics")
def analytics():
    connection = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    department,
                    SUM(amount) AS total_sales,
                    COUNT(*) AS total_orders,
                    AVG(amount) AS average_order_value
                FROM sales
                GROUP BY department
                ORDER BY total_sales DESC
            """)
            results = cursor.fetchall()

        return {"analytics": results}

    finally:
        connection.close()

@app.get("/ask")
def ask_question(question: str):
    connection = pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv('DB_PORT', '3306')),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        cursorclass=pymysql.cursors.DictCursor
    )

    try:
        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT department, SUM(amount) AS total_sales
                FROM sales
                GROUP BY department
            """)
            results = cursor.fetchall()

        question_lower = question.lower()

        if "highest" in question_lower or "top" in question_lower:
            best = max(results, key=lambda row: row["total_sales"])
            return {
                "question": question,
                "answer": f'{best["department"]} has the highest sales.',
                "total_sales": best["total_sales"]
            }

        if "total" in question_lower and "sales" in question_lower:
            total = sum(row["total_sales"] for row in results)
            return {
                "question": question,
                "answer": f"Total sales are {total}.",
                "total_sales": total
            }

        return {
            "question": question,
            "answer": "Try asking: Which department has highest sales? or What are the total sales?"
        }

    finally:
        connection.close()
@app.get("/text-to-sql")
def text_to_sql(question: str):
    connection = None

    try:
        # Generate and validate SQL
        sql = generate_sql(question)

        # Execute validated SELECT query
        connection = get_db_connection()

        with connection.cursor() as cursor:
            cursor.execute(sql)
            results = cursor.fetchall()

        return {
            "question": question,
            "generated_sql": sql,
            "results": results
        }

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    
    except Exception as e:
        print("TEXT-TO-SQL ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Text-to-SQL request failed. Check the backend terminal."
        )

    finally:
        if connection:
            connection.close()

@app.get("/policy-search")
def policy_search(question: str):
    evidence = search_policy(question)

    return {
        "question": question,
        "evidence": evidence
    }
@app.get("/policy-answer")
def policy_answer(question: str):
    return generate_policy_answer(question)

def classify_question(question: str):
    question_lower = question.lower()

    policy_keywords = [
        "policy", "refund", "approval", "manager",
        "rule", "rules", "procedure", "claim",
        "return", "guideline"
    ]

    business_keywords = [
        "sales", "revenue", "department", "product",
        "orders",  "highest", "total",
        "average", "analytics"
    ]

    is_policy = any(word in question_lower for word in policy_keywords)
    is_business = any(word in question_lower for word in business_keywords)

    if is_policy and is_business:
        return "hybrid"
    elif is_policy:
        return "policy"
    elif is_business:
        return "business"
    else:
        return "unclear"


@app.get("/hybrid-ask")
def hybrid_ask(question: str):

    question_lower = question.lower()

    compliance_keywords = [
        "compliance",
        "violation",
        "violations",
        "violate",
        "violated",
        "non-compliant",
        "noncompliant"
    ]

    if "refund" in question_lower and any(
        keyword in question_lower
        for keyword in compliance_keywords
    ):
        compliance_result = compliance_check()

        return {
            "question": question,
            "route": "SQL + Verified Policy + Rules Engine",
            "scope": "All refunds evaluated against rule R003",
            **compliance_result
        }

    route = classify_question(question)
    print("QUESTION:", question)
    print("DETECTED ROUTE:", route)

    if route == "unclear":
        return {
            "question": question,
            "message": "Please ask a clear business or policy question.",
            "route": "unclear"
        }

    try:
        if route == "policy":
            result = generate_policy_answer(question)

            return {
                "question": question,
                "route": "RAG",
                "answer": result["answer"],
                "sources": result["sources"]
            }

        if route == "business":
            sql = generate_sql(question)
            connection = get_db_connection()

            try:
                with connection.cursor() as cursor:
                    cursor.execute(sql)
                    results = cursor.fetchall()
            finally:
                connection.close()

            return {
                "question": question,
                "route": "SQL",
                "generated_sql": sql,
                "results": results
            }

        if route == "hybrid":
            sql = generate_sql(question)
            connection = get_db_connection()

            try:
                with connection.cursor() as cursor:
                    cursor.execute(sql)
                    results = cursor.fetchall()
            finally:
                connection.close()

            policy_question = "What approval policy applies to refunds above Rs.10000?"
            policy_result = generate_policy_answer(policy_question)
            return {
                "question": question,
                "route": "SQL + RAG",
                "business_results": results,
                "generated_sql": sql,
                "policy_answer": policy_result["answer"],
                "sources": policy_result["sources"]
            }

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    except Exception as e:
        print("HYBRID AI ERROR:", repr(e))
        raise HTTPException(
            status_code=500,
            detail="Hybrid AI request failed. Check backend terminal."
        )
@app.get("/compliance-check")
def compliance_check():
    connection = None
    policy_evidence = verify_policy_evidence()

    if not policy_evidence["verified"]:
        return {
            "engine": "EvidenceIQ Compliance Engine",
            "rule_id": "R003",
            "status": "INSUFFICIENT_EVIDENCE",
            "reason": policy_evidence["reason"],
            "policy_evidence": policy_evidence,
            "results": []
        }

    try:
        rag_evidence = search_policy(
            "What is the manager approval policy for refunds?"
        )

        verified_chunks = [
            item for item in rag_evidence
            if item["source"] == policy_evidence["source"]
            and policy_evidence["exact_text"] in
            item["text"].splitlines()
        ]

        if not verified_chunks:
            return {
                "engine": "EvidenceIQ Compliance Engine",
                "rule_id": "R003",
                "status": "INSUFFICIENT_EVIDENCE",
                "reason": "RAG evidence does not match verified policy.",
                "policy_evidence": policy_evidence,
                "results": []
            }

        connection = get_db_connection()

        sql = """
            SELECT
                refund_id,
                sale_id,
                amount,
                refund_date,
                manager_approved,
                department_reviewed
            FROM refunds
            ORDER BY refund_id
        """

        with connection.cursor() as cursor:
            cursor.execute(sql)
            refunds = cursor.fetchall()

        results = []

        for row in refunds:
            approval = row["manager_approved"]

            if approval == 1:
                approval = True
            elif approval == 0:
                approval = False
            else:
                approval = None

            result = check_refund_compliance(
                refund_id=row["refund_id"],
                amount=row["amount"],
                manager_approved=approval
            )

            result["sale_id"] = row["sale_id"]
            result["refund_date"] = row["refund_date"]

            results.append(result)

        summary = {
            "total_refunds": len(results),
            "compliant": sum(
                r["status"] == "COMPLIANT"
                for r in results
            ),
            "violations": sum(
                r["status"] == "VIOLATION"
                for r in results
            ),
            "insufficient_evidence": sum(
                r["status"] == "INSUFFICIENT_EVIDENCE"
                for r in results
            )
        }

        return {
            "engine": "EvidenceIQ Compliance Engine",
            "rule_id": "R003",
            "policy_evidence": policy_evidence,
            "rag_evidence": verified_chunks,
            "generated_sql": sql.strip(),
            "summary": summary,
            "results": results
        }

    except Exception as e:
        print("COMPLIANCE ERROR:", repr(e))

        raise HTTPException(
            status_code=500,
            detail="Compliance check failed."
        )

    finally:
        if connection:
            connection.close()
@app.on_event("startup")
def initialize_policy_index():
    from app.rag import index_policy
    chunks = index_policy()
    print(f"Policy index initialized: {chunks} chunks")


