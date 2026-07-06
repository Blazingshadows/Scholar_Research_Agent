# 🧠 AI Research Paper Skeptic Agent

> An orchestrated multi-agent research assistant that critically analyzes academic papers by extracting claims, mapping evidence, detecting limitations, leveraging long-term research memory and similarity retrieval, and generating explainable reviewer-style skepticism reports.

---

## 📌 Problem Statement

Researchers and students often read papers passively, accepting claims without critically evaluating whether the presented evidence adequately supports them.

Existing solutions such as:

- PDF Chatbots
- Paper Summarizers
- Generic RAG Systems
- Research Search Engines

primarily answer:

> "What does this paper say?"

They rarely answer:

> "Why should I believe this paper?"

This project aims to bridge that gap by building an AI-powered **Research Paper Skeptic Agent** that performs evidence-backed critical analysis instead of simple summarization.

---

## 🎯 Project Objectives

The system helps users:

✅ Understand the paper's key contributions

✅ Extract important research claims

✅ Verify whether claims are supported by evidence

✅ Identify explicit and potential limitations

✅ Generate reviewer-style critical questions

✅ Retrieve similar previously analyzed papers

✅ Produce explainable skepticism reports

---

## 🚀 Key Features

### 📑 Section-Aware Paper Understanding

The system parses papers into:

- Abstract
- Introduction
- Methodology
- Results
- Discussion
- Conclusion

This enables section-specific reasoning rather than treating the paper as one large text document.

---

### 🔍 Claim Extraction

Automatically identifies:

- Performance claims
- Novelty claims
- Generalization claims
- Practical impact claims

Example:

> "Our method improves accuracy by 12%."

---

### 📚 Evidence Mapping (RAG)

Every extracted claim is linked to supporting evidence retrieved from the paper.

Example:

| Claim | Evidence |
|---------|---------|
| Improves accuracy by 12% | Results section, Table 4 |

---

### ⚖️ Support Strength Assessment

Instead of arbitrary numerical scores, evidence quality is classified as:

- 🟢 Strong
- 🟡 Medium
- 🔴 Weak

This improves interpretability and reduces false precision.

---

### 🤔 Skeptic Analysis

The Skeptic Agent performs:

#### Cross-Section Consistency Analysis

Example:

**Conclusion**

> "Our model generalizes well."

**Results**

> Evaluated on only one dataset.

**Potential Concern**

> Generalization claim may be overstated.

---

#### Limitation Detection

Two categories:

##### Explicit Limitations

Mentioned by the authors.

##### Potential Limitations

Inferred by the system based on evidence.

---

#### Reviewer Question Generation

Examples:

- Why were stronger baselines omitted?
- Was statistical significance evaluated?
- How would performance change on additional datasets?

---

### 🧠 Long-Term Research Memory

The system stores findings from previously analyzed papers.

Stored information includes:

- Executive summaries
- Claims
- Evidence traces
- Limitations
- Reviewer questions

---

### 🔎 Similarity Retrieval

The system can retrieve previously analyzed papers that are semantically similar to the current paper.

Current use:

- Contextual assistance
- Historical reference
- Research insights

Future use:

- Cross-paper comparison
- Novelty assistance
- Literature intelligence

---

### 💬 Chat With Report

Users can interact with generated reports.

Example:

> Why was this limitation flagged?

> Show evidence supporting Claim 3.

> Explain why support strength is weak.

---

### 📢 Research Insights Feed

Generates research highlights from previously analyzed papers.

Example:

> This paper reports a 15% performance improvement but does not provide an ablation study.

---

## 🏗️ System Architecture

```text
PDF Upload
      │
      ▼
Section Parser
      │
      ▼
Orchestrator (LangGraph)
      │
      ▼
Working Memory
      │
      ▼
Claim Agent
      │
      ▼
Evidence Agent (RAG)
      │
      ▼
Memory Agent
      │
      ▼
Skeptic Agent
      │
      ▼
Report Agent
      │
      ▼
Final Skeptic Report
```

---

## 🤖 Multi-Agent Architecture

### Claim Agent

Responsible for:

- Extracting claims
- Deduplicating claims
- Section tagging

---

### Evidence Agent

Responsible for:

- RAG retrieval
- Evidence mapping
- Support strength assessment

---

### Memory Agent

Responsible for:

- Long-term storage
- Similarity retrieval
- Historical context retrieval

---

### Skeptic Agent

Responsible for:

- Cross-section consistency checking
- Limitation detection
- Reviewer question generation
- Evidence validation
- Similar-paper contextualization

---

### Report Agent

Responsible for generating:

- Executive Summary
- Main Claims
- Evidence Mapping
- Limitations
- Reviewer Questions
- Overall Assessment

---

## 🧠 Memory Architecture

### Working Memory

Temporary state used during analysis.

Stores:

```json
{
  "sections": {},
  "claims": [],
  "evidence": [],
  "limitations": [],
  "questions": []
}
```

---

### Long-Term Memory

Persistent storage of previous analyses.

Stores:

```json
{
  "paper_title": "...",
  "summary": "...",
  "claims": [],
  "limitations": [],
  "questions": []
}
```

---

## 📚 Retrieval-Augmented Generation (RAG)

The system uses RAG to reduce hallucinations and improve explainability.

Workflow:

```text
Claim
  │
  ▼
Vector Search
  │
  ▼
Relevant Chunks
  │
  ▼
Evidence Trace
```

This ensures that critiques remain grounded in the paper itself.

---

## 🛠️ Technology Stack

### Frontend

- Next.js
- Tailwind CSS

### Backend

- FastAPI

### Orchestration

- LangGraph

### LLMs

Primary:
- Gemini 2.5 Flash

Premium Evaluation:
- Claude Sonnet

Fallback:
- Qwen 3 14B (Ollama)

### Vector Database

- ChromaDB

### Embeddings

- all-MiniLM-L6-v2

### PDF Processing

- PyMuPDF

### Data Processing

- Pandas
- NumPy

---

## 📊 Evaluation Methodology

### Objective Evaluation

#### Claim Extraction

Metrics:

- Precision
- Recall
- F1 Score

#### Evidence Retrieval

Metrics:

- Top-K Accuracy
- Retrieval Relevance

---

### Human Evaluation

Generated reports are evaluated on:

| Metric | Description |
|----------|-------------|
| Usefulness | Helps understand the paper faster |
| Explainability | Critiques are evidence-backed |
| Limitation Quality | Meaningful concerns raised |
| Reviewer Questions | Insightfulness of questions |
| Overall Report Quality | Practical usefulness |

---

## 📂 Project Structure

```text
AI-Research-Paper-Skeptic-Agent/
│
├── app/
│   ├── frontend/
│   └── backend/
│
├── agents/
│   ├── claim_agent.py
│   ├── evidence_agent.py
│   ├── memory_agent.py
│   ├── skeptic_agent.py
│   └── report_agent.py
│
├── memory/
│   ├── working_memory.py
│   └── long_term_memory.py
│
├── rag/
│   ├── chunking.py
│   ├── embeddings.py
│   └── retrieval.py
│
├── data/
│
├── docs/
│   ├── architecture.md
│   ├── project_report.md
│   └── presentation/
│
├── notebooks/
│
├── tests/
│
├── requirements.txt
│
└── README.md
```

---

## 📈 Future Scope

### Cross-Paper Comparison

Compare:

- Claims
- Methods
- Findings
- Limitations

across multiple papers.

---

### Novelty Assistance

Identify:

- Similar work
- Potential overlaps
- Historical context

for new research.

---

### Research Knowledge Graph

Visualize relationships between:

- Papers
- Claims
- Concepts
- Findings

Inspired by:

- Obsidian Graph View
- Semantic Scholar
- Consensus

---

### Literature Intelligence System

Transform the project into a broader research analysis platform.

---

## 👥 Target Users

- Students
- Researchers
- Peer Reviewers
- Academic Institutions
- Research Labs

---

## 🎯 Final Vision

We are not building another PDF chatbot.

We are building an explainable AI research assistant that helps humans think critically about research by connecting claims to evidence, surfacing limitations, preserving institutional memory, and encouraging scientific skepticism.