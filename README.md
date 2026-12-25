<div align="center">

# Resolve AI

### AI-Powered IT Support & Enterprise Knowledge Management Platform

**Solve once. Resolve together.**

A multi-tenant AI support platform that transforms historical support tickets,
internal documentation and verified resolutions into reusable organizational knowledge.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-1C3C3C?style=for-the-badge&logo=langchain&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)

[Overview](#overview) •
[Features](#features) •
[Architecture](#system-architecture) •
[Evaluation](#retrieval-evaluation) •
[Installation](#installation) •
[Roadmap](#roadmap)

</div>

---

## Table of Contents

- [Overview](#overview)
- [Problem Statement](#problem-statement)
- [Proposed Solution](#proposed-solution)
- [Features](#features)
- [System Architecture](#system-architecture)
- [RAG Pipeline](#rag-pipeline)
- [Knowledge Ingestion](#knowledge-ingestion)
- [Human-in-the-Loop Learning](#human-in-the-loop-learning)
- [Multi-Tenant Architecture](#multi-tenant-architecture)
- [Technology Stack](#technology-stack)
- [Retrieval Evaluation](#retrieval-evaluation)
- [Performance Monitoring](#performance-monitoring)
- [Project Structure](#project-structure)
- [Installation](#installation)
- [Testing](#testing)
- [Security](#security)
- [Limitations](#limitations)
- [Roadmap](#roadmap)
- [Author](#author)

---

## Overview

Resolve AI is a full-stack, AI-powered technical support platform designed
for individuals and organizations.

It combines Retrieval-Augmented Generation (RAG), semantic search,
vector databases and human-in-the-loop feedback to help users troubleshoot
technical problems using relevant historical knowledge.

The platform supports two independent workspace experiences.

- **Personal Workspace** — An AI troubleshooting assistant with private
  conversations, attachments and reusable personal solutions.
- **Organization Workspace** — A shared IT support environment with
  organization-specific knowledge, external integrations, role-based
  permissions, ticket escalation and administrative analytics.

The system retrieves relevant knowledge before generating responses and
supports general AI-assisted troubleshooting when reliable evidence is
unavailable.

### Key Engineering Highlights

| Metric | Result |
|---|---:|
| Historical GitHub issues indexed | 500 |
| Embedding dimensions | 384 |
| Retrieval evaluation corpus | 519 issues |
| Verified duplicate evaluation queries | 30 |
| Semantic Hit Rate@3 | 86.67% |
| Keyword Hit Rate@3 | 60.00% |
| Hybrid Hit Rate@3 | 73.33% |
| Semantic MRR@3 | 0.8000 |
| Improvement over keyword retrieval | 26.67 percentage points |
| External knowledge integrations | 3 |
| Workspace types | 2 |

Retrieval metrics were measured on a curated VS Code duplicate-issue
benchmark. They measure retrieval effectiveness and do not represent
overall troubleshooting accuracy.

---

## Problem Statement

Organizations frequently encounter recurring technical issues whose
solutions have already been discovered.

However, relevant information is often distributed across:

- Historical support tickets
- Internal documentation
- Google Drive folders
- GitHub issues
- Jira projects
- Previous employee conversations
- Individual IT engineers' knowledge

This fragmentation creates several challenges.

- Repeated troubleshooting of previously resolved incidents
- Difficulty identifying semantically similar problems
- Limited reuse of verified technical resolutions
- Manual ticket classification and escalation
- Loss of organizational knowledge
- Limited visibility into recurring support problems

General-purpose AI assistants can provide troubleshooting advice, but
organization-specific assistance requires access to authorized internal
knowledge and support workflows.

---

## Proposed Solution

Resolve AI provides a centralized intelligence layer over an
organization's existing technical knowledge.

When a user reports an issue, the platform:

1. Converts the incoming query into a numerical embedding.
2. Searches authorized knowledge using vector similarity.
3. Identifies potentially related incidents and verified solutions.
4. Classifies the issue and suggests a responsible team.
5. Extracts relevant supporting evidence.
6. Generates a contextual response using Gemini.
7. Streams the response to the user.
8. Stores the conversation and collects feedback.
9. Allows unresolved organization issues to be escalated to IT.
10. Makes approved resolutions available for future retrieval.

### Example Business Scenario

An employee reports:

> I am receiving error E402 while accessing the internal payroll portal.

The organization's IT administrator investigates the issue and identifies
an expired internal security certificate as the cause.

The administrator resolves the escalation and saves the approved
solution to the organization's knowledge base.

Later, another employee reports:

> My salary portal stopped working after the latest security update.

Semantic retrieval can identify the previously approved resolution even
when the wording differs.

This workflow is intended to reduce repetitive investigations and
preserve institutional knowledge.

---

## Features

### AI-Powered Support

- Retrieval-Augmented Generation
- Semantic similarity search
- Duplicate incident detection
- Automatic ticket categorization
- Team recommendation
- Evidence-based response generation
- General LLM fallback
- Context-aware follow-up conversations
- Real-time response streaming
- Screenshot and image attachments
- Configurable response styles

### Personal Workspace

- Personalized AI troubleshooting
- Private conversation history
- Personal verified knowledge base
- Conversation search
- Rename, pin and delete conversations
- User profile management
- Password management
- Account switching
- Light, dark and premium themes

### Organization Workspace

- Organization creation and management
- Invite-code-based membership
- Rotatable invitation codes
- Administrator and employee roles
- Organization-specific knowledge retrieval
- Shared verified solutions
- Document ingestion
- External knowledge synchronization
- IT ticket escalation
- Administrative analytics

### Knowledge Management

- PDF, DOCX, CSV, TXT and Markdown ingestion
- Text extraction and overlapping chunking
- Vector embedding generation
- Document-level knowledge management
- Manual verified solution creation
- Feedback-based knowledge expansion
- Organization-specific knowledge visibility

### External Integrations

| Integration | Supported functionality |
|---|---|
| Google Drive | Import documents, spreadsheets and supported files |
| GitHub | Import repository issues and discussions from issue comments |
| Jira Cloud | Import issues, descriptions, resolutions and comments |
| Manual Upload | Import internal documentation and historical support data |

### Administrative Dashboard

- Total support tickets
- Knowledge-grounded response percentage
- Helpful response rate
- Open escalations
- Organization membership
- Knowledge-base document count
- Fourteen-day ticket trends
- Category distribution
- Knowledge-source distribution
- Active member statistics

---

## System Architecture

Resolve AI follows a layered architecture that separates the presentation
layer, application services, AI pipeline, integrations and persistent
storage.

```mermaid
flowchart TB

    subgraph CLIENT["Presentation Layer"]
        U[Individual User]
        E[Employee]
        A[IT Administrator]
        UI[React + Vite]
        U --> UI
        E --> UI
        A --> UI
    end

    subgraph GATEWAY["Web Server"]
        C[Caddy Reverse Proxy]
    end

    subgraph API["Backend - FastAPI"]
        AUTH[Authentication]
        ORG[Organization Management]
        TICKET[Ticket Management]
        KB[Knowledge Management]
        ADMIN[Analytics and Escalations]
    end

    subgraph AI["AI and Retrieval Layer"]
        TRIAGE[Triage Service]
        EMB[Embedding Model]
        SEARCH[Vector Retrieval]
        DUP[Duplicate Detection]
        ROUTE[Ticket Routing]
        EVID[Evidence Extraction]
        LLM[LangChain + Gemini]
    end

    subgraph STORAGE["Persistence Layer"]
        PG[(PostgreSQL)]
        VECTOR[(pgvector)]
        CACHE[(Model Cache)]
    end

    subgraph SOURCES["External Knowledge Sources"]
        DRIVE[Google Drive]
        GH[GitHub]
        JIRA[Jira]
        DOC[Internal Documents]
    end

    UI --> C
    C --> AUTH
    C --> ORG
    C --> TICKET
    C --> KB
    C --> ADMIN

    TICKET --> TRIAGE
    TRIAGE --> EMB
    EMB --> SEARCH
    SEARCH --> VECTOR
    SEARCH --> DUP
    TRIAGE --> ROUTE
    DUP --> EVID
    EVID --> LLM
    TRIAGE --> LLM
    LLM --> TICKET

    AUTH --> PG
    ORG --> PG
    TICKET --> PG
    ADMIN --> PG

    DRIVE --> KB
    GH --> KB
    JIRA --> KB
    DOC --> KB

    KB --> EMB
    KB --> VECTOR
    EMB --> CACHE

    style CLIENT fill:#ede9fe,stroke:#7c3aed,color:#111827
    style GATEWAY fill:#dbeafe,stroke:#2563eb,color:#111827
    style API fill:#dcfce7,stroke:#16a34a,color:#111827
    style AI fill:#fef3c7,stroke:#d97706,color:#111827
    style STORAGE fill:#e0f2fe,stroke:#0284c7,color:#111827
    style SOURCES fill:#fce7f3,stroke:#db2777,color:#111827
```

PostgreSQL and pgvector are shown separately to illustrate their logical
responsibilities. pgvector runs as an extension within PostgreSQL.

---

## RAG Pipeline

Retrieval-Augmented Generation enables the language model to generate
responses using relevant knowledge retrieved from the database.

```mermaid
flowchart TD

    A[Incoming Support Query] --> B[Authenticate User]
    B --> C[Resolve Workspace and Permissions]
    C --> D[Generate 384-D Query Embedding]
    D --> E[Authorized pgvector Search]
    E --> F[Retrieve Workspace-Specific Matches]

    F --> G{Relevant Verified Solution?}

    G -->|Yes| H[Prioritize Verified Knowledge]
    G -->|No| I{Potential Duplicate?}

    I -->|Yes| J[Extract Historical Evidence]
    I -->|No| K[General Gemini Fallback]

    H --> L[Construct Grounded Prompt]
    J --> L

    L --> M[Gemini Response Generation]
    K --> M

    M --> N[Stream Response]
    N --> O[Persist Conversation]
    O --> P[Collect User Feedback]

    style A fill:#ede9fe,stroke:#7c3aed,color:#111827
    style E fill:#dbeafe,stroke:#2563eb,color:#111827
    style H fill:#dcfce7,stroke:#16a34a,color:#111827
    style J fill:#dcfce7,stroke:#16a34a,color:#111827
    style K fill:#fef3c7,stroke:#d97706,color:#111827
    style M fill:#fce7f3,stroke:#db2777,color:#111827
```

### Response Generation Strategies

| Strategy | Description |
|---|---|
| Verified Knowledge | Prioritizes relevant previously approved solutions |
| RAG | Generates responses using retrieved historical evidence |
| LLM Fallback | Provides general troubleshooting when reliable evidence is unavailable |

### Semantic Search

Incoming queries and historical documents are represented as
384-dimensional embeddings using SentenceTransformers.

The organization document ingestion pipeline uses
`BAAI/bge-small-en-v1.5`.

Cosine similarity measures the directional similarity between two vectors.

$$
\text{Cosine Similarity}(A,B)=
\frac{A \cdot B}{\|A\|\|B\|}
$$

The application uses pgvector's cosine distance operator to rank
authorized knowledge entries and converts the distance into a similarity
score.

$$
\text{Similarity}=1-\text{Cosine Distance}
$$

Similarity scores support retrieval decisions. They are not calibrated
probabilities that two incidents share the same root cause.

---

## Knowledge Ingestion

Resolve AI supports importing organizational knowledge from multiple
sources into a common searchable representation.

```mermaid
flowchart TD

    A[Google Drive] --> E[Knowledge Ingestion Service]
    B[GitHub Issues] --> E
    C[Jira Tickets] --> E
    D[Uploaded Documents] --> E

    E --> F[Extract Text and Metadata]
    F --> G[Clean and Normalize Content]
    G --> H[Split into Overlapping Chunks]
    H --> I[Generate Vector Embeddings]
    I --> J[Attach Organization and Source Metadata]
    J --> K[(PostgreSQL + pgvector)]

    K --> L[Authorized Semantic Retrieval]
    L --> M[Contextual AI Response]

    style E fill:#ede9fe,stroke:#7c3aed,color:#111827
    style I fill:#fef3c7,stroke:#d97706,color:#111827
    style K fill:#dbeafe,stroke:#2563eb,color:#111827
    style M fill:#dcfce7,stroke:#16a34a,color:#111827
```

### Document Processing Configuration

| Parameter | Configuration |
|---|---|
| Supported formats | PDF, DOCX, CSV, TXT, MD |
| Maximum upload size | 10 MB |
| Chunking strategy | Overlapping text chunks |
| Approximate chunk size | 1,000 characters |
| Embedding dimensions | 384 |
| Vector storage | PostgreSQL with pgvector |
| Similarity metric | Cosine similarity |

Each document is associated with a document identifier so its related
chunks can be managed together during deletion and replacement.

PDF extraction requires a compatible PDF parser. Scanned documents may
require additional OCR processing.

---

## Human-in-the-Loop Learning

Resolve AI enables IT administrators to convert resolved incidents into
reusable organizational knowledge.

```mermaid
flowchart TD

    A[Employee Reports Issue] --> B[AI Troubleshooting]
    B --> C{Issue Resolved?}

    C -->|Yes| D[Collect Feedback]
    C -->|No| E[Escalate to IT]

    E --> F[Assign Priority and Engineer]
    F --> G[Investigate Incident]
    G --> H[Record Resolution]

    H --> I{Approve for Knowledge Base?}
    I -->|Yes| J[Generate Resolution Embedding]
    I -->|No| K[Retain Ticket History]

    J --> L[(Organization Knowledge Base)]
    L --> M[Future Similar Queries]
    M --> B

    style E fill:#fee2e2,stroke:#dc2626,color:#111827
    style H fill:#fef3c7,stroke:#d97706,color:#111827
    style J fill:#dcfce7,stroke:#16a34a,color:#111827
    style L fill:#dbeafe,stroke:#2563eb,color:#111827
```

### Escalation Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Open
    Open --> InProgress
    InProgress --> Resolved
    Resolved --> Closed
    Closed --> [*]
```

### Supported Priorities

- Low
- Medium
- High
- Critical

The knowledge base expands through approved resolutions and feedback.
The underlying embedding model and Gemini model are not retrained when
new conversations are submitted.

---

## Multi-Tenant Architecture

Resolve AI supports multiple organizations within a shared application
and database infrastructure.

Workspace membership and knowledge visibility determine which records
are eligible for retrieval.

```mermaid
flowchart TD

    A[Authenticated User] --> B{Workspace Selection}

    B --> P[Personal Workspace]
    B --> O[Organization Workspace]

    P --> P1[Personal Conversations]
    P --> P2[Private Verified Solutions]
    P --> P3[Public Historical Issues]

    O --> M[Validate Membership]
    M --> R{Organization Role}

    R -->|Employee| E[Employee Workspace]
    R -->|Admin| D[Administrator Workspace]

    E --> E1[Organization Knowledge]
    E --> E2[Own Tickets]
    E --> E3[Escalate Issues]

    D --> D1[Manage Knowledge]
    D --> D2[Manage Members]
    D --> D3[Manage Integrations]
    D --> D4[Resolve Escalations]
    D --> D5[View Analytics]

    style P fill:#ede9fe,stroke:#7c3aed,color:#111827
    style O fill:#dbeafe,stroke:#2563eb,color:#111827
    style E fill:#dcfce7,stroke:#16a34a,color:#111827
    style D fill:#fef3c7,stroke:#d97706,color:#111827
```

### Role-Based Access Control

| Capability | Employee | Administrator |
|---|:---:|:---:|
| Access organization assistant | ✅ | ✅ |
| Search organization knowledge | ✅ | ✅ |
| View authorized documents | ✅ | ✅ |
| Manage own conversations | ✅ | ✅ |
| Escalate technical issues | ✅ | ✅ |
| Upload organization documents | ❌ | ✅ |
| Manage verified solutions | ❌ | ✅ |
| Configure external integrations | ❌ | ✅ |
| Manage organization members | ❌ | ✅ |
| Resolve organization escalations | ❌ | ✅ |
| Access administrative analytics | ❌ | ✅ |
| Delete organization | ❌ | ✅ |

Organization-level access controls are designed to prevent
cross-organization retrieval. External source permissions and tenant
isolation require dedicated validation before production deployment.

---

## Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| Programming | Python 3.12 | Backend and AI services |
| Frontend | React | User interface |
| Build Tool | Vite | Frontend development and bundling |
| Styling | CSS | Responsive layouts and themes |
| Backend | FastAPI | REST APIs and streaming |
| Data Validation | Pydantic | Request and response validation |
| ORM | SQLAlchemy | Database interaction |
| Database | PostgreSQL 17 | Persistent relational storage |
| Vector Database | pgvector | Embedding storage and similarity search |
| Embeddings | SentenceTransformers | Semantic text representations |
| Machine Learning | PyTorch | Embedding model inference |
| Keyword Retrieval | Scikit-learn | TF-IDF and cosine similarity |
| LLM | Google Gemini | Contextual response generation |
| LLM Framework | LangChain | Prompt and model orchestration |
| Authentication | JWT | Application authentication |
| Password Security | Argon2 | Password hashing |
| Credential Encryption | Fernet | Integration credential protection |
| Containerization | Docker | Application packaging |
| Orchestration | Docker Compose | Local service management |
| Reverse Proxy | Caddy | Frontend hosting and API proxying |
| Testing | Pytest | Automated testing |

---

## Retrieval Evaluation

A major engineering objective was to evaluate whether semantic search
improves the retrieval of previously reported technical incidents.

Three retrieval approaches were implemented and compared.

### 1. Keyword Retrieval

- TF-IDF vectorization
- Cosine similarity
- Lexical matching
- Baseline retrieval approach

### 2. Semantic Retrieval

- Dense sentence embeddings
- Semantic similarity matching
- Cosine similarity
- Retrieval of differently worded technical issues

### 3. Hybrid Retrieval

- Combination of keyword and semantic rankings
- Reciprocal Rank Fusion (RRF)

The RRF scoring function is defined as:

$$
\text{RRF}(d)=\sum_{r \in R}\frac{1}{k+\text{rank}_r(d)}
$$

Where:

- `d` represents a candidate document.
- `R` represents the participating retrieval rankings.
- `k` represents the rank smoothing constant.
- `rank` represents the document's position in a ranking.

### Evaluation Dataset

Public issues from the
[Microsoft VS Code repository](https://github.com/microsoft/vscode/issues)
were used as a proxy for real-world technical support tickets.

```mermaid
flowchart TD

    A[GitHub Issue Tracker] --> B[Collect Duplicate-Labelled Reports]
    B --> C[Extract Original Issue References]
    C --> D[Review Duplicate Relationships]

    D --> E[30 Verified Evaluation Queries]
    D --> F[19 Unique Original Issues]

    G[500 Historical Background Issues] --> H[Evaluation Corpus]
    F --> H

    H --> I[519 Searchable Issues]

    E --> J[Retrieval Evaluation]
    I --> J

    J --> K[Keyword Search]
    J --> L[Semantic Search]
    J --> M[Hybrid Search]

    K --> N[Compare Retrieval Metrics]
    L --> N
    M --> N

    style E fill:#ede9fe,stroke:#7c3aed,color:#111827
    style I fill:#dbeafe,stroke:#2563eb,color:#111827
    style N fill:#dcfce7,stroke:#16a34a,color:#111827
```

| Dataset Component | Count |
|---|---:|
| Duplicate-labelled reports collected | 40 |
| Verified evaluation queries | 30 |
| Unique original target issues | 19 |
| Background issues | 500 |
| Total evaluation corpus | 519 |
| Retrieved candidates per query | 3 |

The evaluation corpus was constructed separately from the application's
original 500-issue knowledge base.

### Experimental Results

| Retrieval Method | Hits | Hit Rate@3 | Precision@3 | Recall@3 | MRR@3 |
|---|---:|---:|---:|---:|---:|
| Keyword | 18/30 | 60.00% | 0.2000 | 0.6000 | 0.5111 |
| **Semantic** | **26/30** | **86.67%** | **0.2889** | **0.8667** | **0.8000** |
| Hybrid RRF | 22/30 | 73.33% | 0.2444 | 0.7333 | 0.6944 |

### Retrieval Performance Comparison

```mermaid
xychart-beta
    title "Retrieval Hit Rate at Top 3"
    x-axis ["Keyword", "Semantic", "Hybrid"]
    y-axis "Hit Rate (%)" 0 --> 100
    bar [60, 86.67, 73.33]
```

### Evaluation Metrics

| Metric | Interpretation |
|---|---|
| Hit Rate@3 | Fraction of queries whose expected original appeared in the top three |
| Precision@3 | Fraction of retrieved candidates matching the labelled target |
| Recall@3 | Fraction of labelled relevant targets retrieved |
| MRR@3 | Average reciprocal rank of the first correct result within the top three |

Each evaluation query has one labelled original issue. Consequently,
Hit Rate@3 and Recall@3 are equivalent in this experiment.

### Key Findings

- Semantic retrieval achieved the highest measured Hit Rate@3.
- Semantic retrieval found eight additional targets compared with TF-IDF.
- Semantic retrieval improved Hit Rate@3 by 26.67 percentage points.
- Hybrid retrieval outperformed keyword search but underperformed
  standalone semantic retrieval on this dataset.
- Semantic retrieval failed to retrieve the expected original in four cases.

These findings motivated the selection of semantic vector retrieval for
the primary application workflow.

### Evaluation Limitations

The benchmark contains 30 queries and 19 unique original issues.
Several queries share the same target.

The evaluation measures retrieval of known duplicate relationships.
It does not independently establish:

- False-positive rates on unrelated queries
- Accuracy of generated troubleshooting advice
- Organization-specific retrieval performance
- Production-scale retrieval performance
- Complete historical reconstruction of issue content

Further evaluation with larger datasets, negative examples and
organization-specific documents is required.

### Evaluation Scripts

| Script | Purpose |
|---|---|
| `build_evaluation_dataset.py` | Collect candidate duplicate relationships |
| `build_evaluation_corpus.py` | Construct the searchable evaluation corpus |
| `index_evaluation_corpus.py` | Generate evaluation embeddings |
| `evaluate_retrieval.py` | Compare retrieval algorithms |
| `evaluate_reranker.py` | Evaluate reranking experiments |
| `analyze_retrieval_errors.py` | Investigate retrieval failures |
| `benchmark_retrieval.py` | Measure retrieval latency |

---

## Performance Monitoring

The backend includes request-level performance instrumentation for
measuring:

- Model initialization
- Semantic retrieval
- Duplicate detection
- Ticket routing
- Evidence extraction
- Time to first generated text
- Complete response generation
- Database persistence
- Total processing time

### Example Local RAG Request

The following measurements were captured from a local Docker deployment.

| Operation | Time |
|---|---:|
| Semantic retrieval | 482 ms |
| Duplicate detection | <1 ms |
| Ticket routing | 2 ms |
| Evidence extraction | 272 ms |
| Total preparation | 757 ms |
| Generator time to first text | 1.165 s |
| Total time to first text | 1.925 s |
| Complete generation | 2.560 s |
| Database persistence | 49 ms |
| **Total backend processing** | **3.371 s** |

### Streaming Verification

| Measurement | Result |
|---|---:|
| Received response chunks | 20 |
| Assembled response length | 2,126 characters |
| Persisted response length | 2,126 characters |

These values represent one observed local request. They exclude service
initialization and browser rendering and should not be interpreted as
production latency guarantees.

---

## Project Structure

```text
resolve-ai/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── rag/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   │   ├── attachment_service.py
│   │   │   ├── conversation_service.py
│   │   │   ├── duplicate_service.py
│   │   │   ├── evidence_service.py
│   │   │   ├── integration_service.py
│   │   │   ├── knowledge_service.py
│   │   │   ├── reply_service.py
│   │   │   ├── retrieval_service.py
│   │   │   ├── routing_service.py
│   │   │   ├── triage_service.py
│   │   │   └── vector_retrieval_service.py
│   │   └── main.py
│   ├── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── requirements-dev.txt
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── main.jsx
│   │   └── style.css
│   ├── Dockerfile
│   ├── Caddyfile
│   └── package.json
│
├── scripts/
│   ├── fetch_issues.py
│   ├── clean_issues.py
│   ├── index_issues.py
│   ├── migrate_issues.py
│   ├── evaluate_retrieval.py
│   ├── evaluate_reranker.py
│   ├── benchmark_retrieval.py
│   └── ...
│
├── data/
│   └── evaluation/
│
├── docs/
├── compose.yaml
├── .dockerignore
├── .gitignore
└── README.md
```

The structure above highlights the main application components.
Generated datasets, local environments and private configuration files
are excluded from version control.

---

## Installation

### Prerequisites

- Python 3.12
- Docker Desktop or Docker Engine
- Docker Compose
- Git
- Google Gemini API key
- Node.js and npm for local frontend development
- GitHub token for authenticated issue collection

### 1. Clone the repository

```bash
git clone https://github.com/Sourav-glitch-ctrl/Resolve-AI.git
cd resolve-ai
```

### 2. Create a Python virtual environment

#### Windows PowerShell

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
```

#### Linux or macOS

```bash
python3.12 -m venv .venv312
source .venv312/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r backend/requirements-dev.txt
```

Verify the installation.

```bash
python -m pip check
```

### 4. Configure environment variables

Create `backend/.env` for local Python execution.

Create `.env.docker` in the project root for Docker execution.

The core configuration includes:

```env
APP_NAME=Resolve AI
APP_ENV=development

GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model

GOOGLE_CLIENT_ID=your_google_oauth_client_id

GITHUB_REPO=microsoft/vscode
GITHUB_TOKEN=your_github_token
GITHUB_ISSUE_LIMIT=500

JWT_SECRET_KEY=your_generated_secret_key
ACCESS_TOKEN_EXPIRE_MINUTES=60

DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5433/support_triage
```

For Docker execution, change the database connection in `.env.docker`
to use the PostgreSQL container hostname.

```env
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@support-postgres:5432/support_triage
```

Generate a random application secret using:

```bash
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

Additional authentication and integration configuration is required for
optional services.

Never commit real API keys, OAuth secrets, encryption keys, database
passwords or environment files.

### 5. Create the Docker network

The current Compose configuration uses an external Docker network.

```bash
docker network create resolve-network
```

Skip this command if the network already exists.

### 6. Start PostgreSQL with pgvector

For a fresh installation, create a PostgreSQL container using the
pgvector-enabled image.

The following example uses Windows PowerShell.

```powershell
$env:POSTGRES_PASSWORD = Read-Host "Enter a new PostgreSQL password"

docker run --name support-postgres `
  --network resolve-network `
  -e POSTGRES_USER=postgres `
  -e POSTGRES_PASSWORD `
  -e POSTGRES_DB=support_triage `
  -p 127.0.0.1:5433:5432 `
  -v support_pgdata:/var/lib/postgresql/data `
  --restart unless-stopped `
  -d pgvector/pgvector:pg17

Remove-Item Env:POSTGRES_PASSWORD
```

Use the same database password in both application environment files.
URL-encode reserved characters in the database connection URL.

Once PostgreSQL is ready, enable the vector extension.

```bash
docker exec support-postgres psql -U postgres -d support_triage -c "CREATE EXTENSION IF NOT EXISTS vector;"
```

Existing installations should reuse their configured database and
persistent volume.

### 7. Initialize the database

From the project root with the Python environment activated:

```bash
python -m backend.app.database.init_db
```

Verify database connectivity.

```bash
python -m scripts.test_database
```

### 8. Populate the historical knowledge base

Generate the public support dataset and embeddings.

```bash
python -m scripts.fetch_issues
python -m scripts.clean_issues
python -m scripts.index_issues
python -m scripts.migrate_issues
```

The embedding model may be downloaded during the first execution.

The GitHub dataset can change over time as new issues are created and
existing issues are updated.

### 9. Start the application

```bash
docker compose up -d --build
```

Check service status.

```bash
docker compose ps
```

### 10. Access Resolve AI

| Service | Address |
|---|---|
| Application | http://localhost:8080 |
| PostgreSQL | localhost:5433 |
| Backend inside Docker network | http://backend:8000 |

The frontend is served through Caddy, which forwards API requests to
the FastAPI backend.

---

## Docker Architecture

```mermaid
flowchart TB

    USER[Web Browser] -->|Port 8080| FE

    subgraph NET["resolve-network"]

        FE[Frontend Container - React and Caddy]
        BE[Backend Container - FastAPI]
        DB[PostgreSQL 17 with pgvector]

        FE -->|API requests| BE
        BE -->|Port 5432| DB

    end

    BE --> GEMINI[Google Gemini API]
    BE --> GH[GitHub API]
    BE --> DRIVE[Google Drive API]
    BE --> JIRA[Jira API]

    DB --> DATA[(support_pgdata)]
    BE --> MODEL[(Model Cache Volume)]

    style FE fill:#ede9fe,stroke:#7c3aed,color:#111827
    style BE fill:#dcfce7,stroke:#16a34a,color:#111827
    style DB fill:#dbeafe,stroke:#2563eb,color:#111827
    style DATA fill:#fef3c7,stroke:#d97706,color:#111827
    style MODEL fill:#fef3c7,stroke:#d97706,color:#111827
```

### Useful Docker Commands

| Operation | Command |
|---|---|
| Start application | `docker compose up -d` |
| Build all application services | `docker compose up -d --build` |
| Rebuild frontend | `docker compose up -d --build --no-deps frontend` |
| Rebuild backend | `docker compose up -d --build --no-deps backend` |
| Check status | `docker compose ps` |
| View backend logs | `docker compose logs -f backend` |
| View frontend logs | `docker compose logs -f frontend` |
| Stop application services | `docker compose down` |

The independently managed PostgreSQL container is outside the current
Compose service lifecycle.

---

## API Overview

Selected backend endpoints are listed below.

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/login` | Authenticate a user |
| GET | `/auth/me` | Retrieve the current user's profile |

### Ticket Management

| Method | Endpoint | Description |
|---|---|---|
| GET | `/tickets` | Retrieve authorized conversation history |
| POST | `/tickets/stream` | Generate a streaming support response |
| POST | `/tickets/{id}/followup/stream` | Continue an existing conversation |
| POST | `/tickets/{id}/feedback` | Submit response feedback |
| DELETE | `/tickets/{id}` | Delete an authorized conversation |

### Organization Management

| Method | Endpoint | Description |
|---|---|---|
| GET | `/organizations` | List accessible organizations |
| POST | `/organizations` | Create an organization |
| POST | `/organizations/join` | Join using an invitation code |
| GET | `/organizations/{org_id}` | Retrieve organization details |
| PATCH | `/organizations/{org_id}` | Update organization details |
| DELETE | `/organizations/{org_id}` | Delete an organization |

### System

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Backend health check |

---

## Testing

### Run automated backend tests

```bash
python -m pytest backend/tests -v
```

Existing retrieval tests cover basic retrieval behaviour and empty-query
handling.

### Verify database connectivity

```bash
python -m scripts.test_database
```

### Run the CLI troubleshooting assistant

```bash
python -m scripts.test_triage
```

### Benchmark semantic retrieval

```bash
python -m scripts.benchmark_retrieval
```

### Run retrieval evaluation

After preparing the verified evaluation files, corpus and embeddings:

```bash
python -m scripts.evaluate_retrieval
```

### Analyze retrieval errors

```bash
python -m scripts.analyze_retrieval_errors
```

### Evaluate reranking

```bash
python -m scripts.evaluate_reranker
```

Exact reproduction of the reported benchmark requires the original
verified duplicate pairs and historical corpus snapshot.

---

## Security

The application includes security controls for authentication,
authorization and credential management.

- JWT-based application authentication
- Argon2 password hashing
- Organization-level role-based access control
- Workspace-aware knowledge retrieval
- User-specific conversation ownership
- Encrypted integration credentials
- External integration URL validation
- Environment-based secret configuration
- Non-root Docker application user
- Persistent database storage
- Restricted local database port exposure

### Data Privacy

Resolve AI uses a hosted language model for response generation.

Depending on the request, relevant query text, attachments and retrieved
knowledge may be transmitted to the configured AI provider.

Organizations should evaluate their data-handling requirements, source
permissions, retention policies and AI provider agreements before
deploying the application with confidential information.

---

## Engineering Decisions

### Why PostgreSQL with pgvector?

PostgreSQL allows structured application records and vector embeddings
to be managed within the same database infrastructure.

This simplifies the relationship between users, workspaces, tickets,
knowledge records and vector retrieval.

### Why Semantic Retrieval?

Semantic retrieval achieved the strongest results among the three
evaluated approaches on the duplicate-issue benchmark.

It also supports matching technical problems expressed using different
terminology.

### Why RAG Instead of Fine-Tuning?

Organizational documentation and support knowledge change frequently.

RAG allows new knowledge to become searchable through ingestion and
indexing without retraining the underlying language model.

### Why Human-in-the-Loop Verification?

AI-generated suggestions may be incorrect or incomplete.

Administrative approval provides a mechanism for distinguishing
reviewed organizational resolutions from unverified generated answers.

### Why Docker?

Docker packages the application with its runtime dependencies, supports
consistent local execution and separates frontend and backend services.

---

## Limitations

- The initial public knowledge base is primarily focused on VS Code.
- Retrieval evaluation uses a relatively small curated dataset.
- Retrieval similarity does not guarantee an identical root cause.
- General AI-generated responses may contain inaccurate suggestions.
- External integrations depend on third-party availability and permissions.
- Scanned PDFs may require additional OCR support.
- Organization-level and document-level authorization require further testing.
- Production-scale load testing has not yet been completed.
- The current Docker setup requires a separately configured PostgreSQL container.

---

## Roadmap

### Implemented

- [x] Semantic vector retrieval
- [x] Keyword and hybrid retrieval evaluation
- [x] Duplicate incident detection
- [x] Automatic ticket categorization
- [x] Gemini-powered response generation
- [x] Real-time response streaming
- [x] Multi-turn conversations
- [x] Personal knowledge management
- [x] User authentication
- [x] Feedback and response corrections
- [x] Screenshot attachments
- [x] Dual workspaces
- [x] Multi-tenant organization management
- [x] Role-based access control
- [x] Document ingestion
- [x] Google Drive integration
- [x] GitHub integration
- [x] Jira integration
- [x] IT ticket escalation
- [x] Administrative analytics
- [x] Docker containerization

### Planned Improvements

- [ ] Expanded automated integration tests
- [ ] Cross-tenant authorization testing
- [ ] Document-level source permission synchronization
- [ ] OCR for scanned documents
- [ ] Scheduled knowledge synchronization
- [ ] Larger retrieval evaluation datasets
- [ ] Negative-query and false-positive evaluation
- [ ] Automated grounded-response evaluation
- [ ] Database migration management
- [ ] CI/CD using GitHub Actions
- [ ] Production deployment with HTTPS
- [ ] Apple authentication

---

## Author

### Sourav Debasis Patra

Interested in Artificial Intelligence, Generative AI, Machine Learning
and Backend Engineering.

- GitHub — [Sourav-gltich-ctrl](https://github.com/Sourav-glitch-ctrl)
- LinkedIn — [Sourav Patra](https://www.linkedin.com/in/souravpatra07/)

---

<div align="center">

### Resolve AI

**Turning resolved incidents into reusable organizational knowledge.**

Built with Python, FastAPI, React, PostgreSQL and Generative AI.

</div>