# Graph RAG System

![Home Page](asset/home.png)

A full-stack application that combines **Knowledge Graphs** (Neo4j) with **Vector Search** (ChromaDB) for intelligent document question answering. Built to showcase skills relevant to AI Developer roles involving LLMs, RAG systems, and knowledge-based platforms.

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│  Next.js    │────▶│   FastAPI    │────▶│   Neo4j     │
│  Frontend   │◀────│   Backend    │◀────│  Graph DB   │
└─────────────┘     └──────────────┘     └─────────────┘
                              │
                              ▼
                       ┌──────────────┐
                       │  ChromaDB    │
                       │ Vector Store │
                       └──────────────┘
                              │
                              ▼
                       ┌──────────────┐
                       │     LLM      │
                       └──────────────┘
```

### How It Works

1. **Document Upload**: Users upload PDF, DOCX, XLSX, or TXT files
2. **Text Extraction**: Documents are parsed and split into chunks
3. **Entity Extraction**: An LLM extracts entities and relationships from the text
4. **Graph Storage**: Entities and relationships are stored in Neo4j as a knowledge graph
5. **Vector Indexing**: Text chunks are embedded and stored in ChromaDB for similarity search
6. **Question Answering**: When a user asks a question:
   - Vector search finds relevant document chunks from ChromaDB
   - Graph search finds related entities in Neo4j
   - The LLM combines both contexts to generate a comprehensive answer

## Quick Start

### Prerequisites

- **Docker** and **Docker Compose** installed
- **LLM** with an embedding model loaded (e.g., `nomic-embed-text`) and a chat model
- LLM API access

### Running with Docker Compose

```bash
# Clone and enter the project
git clone https://github.com/KelvinCYDev/graph-rag-system.git
cd graph-rag-system

# Start all services
docker compose up --build

# Services will be available at:
# Frontend: http://localhost:3000
# Backend API: http://localhost:8001
# Neo4j Browser: http://localhost:7474
```

### Configuration

Copy the example environment file .env.sample and adjust as needed

## API Endpoints

### Documents

- `POST /api/documents/upload` - Upload a document for processing
- `GET /api/documents/graph?limit=N` - Get graph data for visualization
- `GET /api/documents/delete` - Clear all data from Neo4j and ChromaDB

### Queries

- `POST /api/queries/ask?question=...` - Ask a question (uses both vector + graph)

## Sample Data

The project includes sample documents in `backend/data/`.

## Tech Stack

| Component        | Technology                  |
| ---------------- | --------------------------- |
| Frontend         | Next JS                     |
| Backend          | FastAPI (Python), Uvicorn   |
| Graph Database   | Neo4j                       |
| Vector Store     | ChromaDB                    |
| LLM Inference    | LLM (OpenAI-compatible API) |
| Containerization | Docker, Docker Compose      |

## License

MIT
