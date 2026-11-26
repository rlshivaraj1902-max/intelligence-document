# Intelligence Document
### Multimodal Document Intelligence and Conversational Search System

## About the Project

**Intelligence Document** is an AI-powered application that helps users search, understand, and interact with their documents through natural-language conversations.

Users can upload documents and ask questions about their content. The system uses Retrieval-Augmented Generation (RAG), semantic search, hybrid retrieval, and large language models to generate relevant, context-aware answers with source citations.

## Features

- **Multi-Format Upload:** Supports PDF, DOCX, PPTX, and TXT documents.
- **Document Processing:** Extracts and processes document content.
- **Semantic Search:** Retrieves information based on the meaning of a query.
- **Hybrid Search:** Combines keyword-based and vector-based retrieval.
- **Cross-Encoder Reranking:** Uses a BGE Cross-Encoder to improve retrieval relevance.
- **Conversational Q&A:** Enables users to ask questions and follow-up questions about documents.
- **RAG-Based Responses:** Uses Google Gemini to generate answers grounded in retrieved document content.
- **Source Citations:** Provides document and page references with answers.
- **Document Summarization:** Helps users understand lengthy documents.
- **Multi-Document Comparison:** Supports comparing information across uploaded documents.

## Technology Stack

| Area | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| Vector Database | pgvector |
| AI Model | Google Gemini API |
| Retrieval | Semantic Search, Hybrid Search |
| Reranking | BGE Cross-Encoder |
| Document Processing | PyMuPDF, python-docx, python-pptx, pdfplumber |
| Version Control | Git, GitHub |

## System Workflow

1. Upload documents in supported formats.
2. Extract and process document content.
3. Divide content into meaningful chunks.
4. Generate embeddings for document chunks.
5. Store embeddings in PostgreSQL using pgvector.
6. Retrieve relevant content using hybrid search.
7. Rerank retrieved results using the BGE Cross-Encoder.
8. Pass relevant context to Google Gemini.
9. Generate an answer with supporting document citations.

## Architecture

```text
             Document Upload
                    |
                    v
          Document Extraction
                    |
                    v
             Text Chunking
                    |
                    v
          Embedding Generation
                    |
                    v
          PostgreSQL + pgvector
                    |
                    v
             Hybrid Search
                    |
                    v
          Cross-Encoder Reranking
                    |
                    v
              Gemini LLM
                    |
                    v
         Answer with Citations
```

## Getting Started

### Prerequisites

- Python 3.12
- Node.js and npm
- PostgreSQL
- pgvector PostgreSQL extension
- Google Gemini API key

### 1. Clone the Repository

```bash
git clone https://github.com/rlshivaraj1902-max/intelligence-document.git
cd intelligence-document
```

### 2. Set Up the Backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

Install the backend dependencies:

```bash
pip install -r requirements.txt
```

Configure the required Gemini API key and PostgreSQL connection in your backend `.env` file. Make sure PostgreSQL is running and the pgvector extension is enabled in your database.

Start the backend:

```bash
python -m uvicorn main:app --reload
```

Backend API: `http://127.0.0.1:8000`

API documentation: `http://127.0.0.1:8000/docs`

### 3. Set Up the Frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the local URL displayed by Vite, usually:

`http://localhost:5173`

## Project Objective

The main objective is to build an intelligent document assistant that reduces manual searching and makes it easier to retrieve, understand, and compare information from multiple documents using natural-language conversations.

## Learning Outcomes

This project provided practical experience in:

- Full-stack application development.
- Generative AI and Large Language Models.
- Retrieval-Augmented Generation (RAG).
- Vector databases and embedding generation.
- Semantic and hybrid information retrieval.
- Cross-Encoder reranking.
- API development using FastAPI.
- Building AI-powered applications using React and Python.

## Author

**Shivaraj R L**

M.Tech – Computer Science and Engineering  
Dayananda Sagar University, Bengaluru

[GitHub Profile](https://github.com/rlshivaraj1902-max)
