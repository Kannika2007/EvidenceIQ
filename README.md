
# EvidenceIQ

### A Trustworthy Hybrid AI System for Enterprise Analytics and Policy Intelligence

## Problem Statement

Organizations struggle to access business insights and internal policy information efficiently. Traditional analytics tools require technical knowledge, while conventional AI chatbots may generate inaccurate or unsupported responses.

## Proposed Solution

EvidenceIQ combines structured database analytics and retrieval-augmented generation (RAG) to provide evidence-based answers through a unified AI-powered interface.

## Key Features

- Natural Language to SQL
- Hybrid AI Query Routing
- RAG-Based Policy Intelligence
- Read-Only SQL Safety Guardrails
- Enterprise Analytics Dashboard
- Evidence Verification
- Business Rules Engine

## System Architecture

User Question → Hybrid AI Router → SQL or RAG Pipeline → Evidence-Based Response

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Database | MySQL |
| Generative AI | Google Gemini |
| Vector Database | ChromaDB |
| SQL Validation | SQLGlot |

## Project Structure

```text
EvidenceIQ/
├── app/
│   ├── main.py
│   ├── sql_agent.py
│   ├── rag.py
│   ├── evidence_verifier.py
│   ├── rules_engine.py
│   └── index.html
├── documents/
│   └── sales_policy.txt
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment variables using `.env.example`.
5. Set up the MySQL database and required tables.
6. Start the application:

```bash
uvicorn app.main:app --reload
```

7. Open http://127.0.0.1:8000

## Security

- Environment-based credential management
- Read-only SQL query restrictions
- Restricted database access
- SQL query validation

## Example Use Cases

- What is the total sales revenue?
- Which department generates the highest revenue?
- What is the refund approval policy?
- Do refunds above Rs. 10,000 require manager approval?

## Project Status

Working local prototype. Cloud deployment and final integration testing are pending.

## Future Enhancements

- Advanced autonomous agent workflows
- Role-based access control
- Multi-document intelligence
- Automated evaluation and monitoring
- Enterprise-scale deployment

## Developer

M Kannika  
B.Tech Artificial Intelligence and Data Science
