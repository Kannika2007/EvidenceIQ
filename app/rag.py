import os
from dotenv import load_dotenv
from google import genai
from pathlib import Path
from app.rag import search_policy
from langchain_text_splitters import RecursiveCharacterTextSplitter
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
DOCUMENT_PATH = BASE_DIR / "documents" / "sales_policy.txt"

def load_and_split_policy():
    text = DOCUMENT_PATH.read_text(encoding="utf-8")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=300,
        chunk_overlap=50
    )

    chunks = splitter.split_text(text)
    return chunks

import chromadb

CHROMA_PATH = BASE_DIR / "chroma_db"

def index_policy():
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name="evidenceiq_policy"
    )

    chunks = load_and_split_policy()

    ids = [f"policy_{i}" for i in range(len(chunks))]
    metadatas = [
        {"source": "sales_policy.txt", "chunk": i}
        for i in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        metadatas=metadatas
    )

    return len(chunks)

def search_policy(question: str):
    client = chromadb.PersistentClient(
        path=str(CHROMA_PATH)
    )

    collection = client.get_or_create_collection(
        name="evidenceiq_policy"
    )

    count = collection.count()

    if count == 0:
        return []

    results = collection.query(
        query_texts=[question],
        n_results=min(2, count)
    )

    return [
        {
            "text": document,
            "source": metadata["source"],
            "chunk": metadata.get("chunk"),
            "distance": float(distance)
        }
        for document, metadata, distance in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        )
    ]
def generate_policy_answer(question: str):
    evidence = search_policy(question)

    if not evidence:
        return {
            "answer": "I couldn't find relevant evidence in the policy document.",
            "sources": []
        }

    context = "\n\n".join(item["text"] for item in evidence)

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    prompt = f"""
You are EvidenceIQ, a trustworthy policy assistant.

Answer the user's question using ONLY the policy evidence below.
If the evidence does not contain the answer, say:
"I couldn't find this information in the policy document."

Do not invent rules or details.
Keep the answer concise.

Policy evidence:
{context}

User question:
{question}
"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt
    )

    return {
        "answer": response.text,
        "sources": list(set(item["source"] for item in evidence))
    }