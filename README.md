# Graph RAG System

![Home Page](asset/home.jpg)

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

## Tech Stack

| Component        | Technology                  |
| ---------------- | --------------------------- |
| Frontend         | Next JS                     |
| Backend          | FastAPI (Python), Uvicorn   |
| Graph Database   | Neo4j                       |
| Vector Store     | ChromaDB                    |
| LLM Inference    | LLM (OpenAI-compatible API) |
| Containerization | Docker, Docker Compose      |

## Screenshots

![Upload Receipt](asset/uploaded.jpg)
![Graph View 1](asset/graph.jpg)
![Graph View 2](asset/graph1.jpg)
![Graph View 3](asset/graph2.jpg)
![Ask Question](asset/ask.jpg)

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

## Testing

Run the backend API tests with pytest:

```bash
# From project root, with backend services running (Docker Compose)
cd backend
python -m pytest tests/test_api.py -v
```

### What the tests cover

| Test Class   | Tests | Description                                                          |
| ------------ | ----- | -------------------------------------------------------------------- |
| `TestHealth` | 1     | Health check endpoint (`/health`)                                    |
| `TestUpload` | 3     | Upload TXT file, unsupported type rejection, missing file validation |
| `TestGraph`  | 1     | Graph data retrieval (`/api/documents/graph`)                        |
| `TestAsk`    | 2     | Ask a question, empty question rejection                             |

### Prerequisites for testing

- Backend API running at `http://localhost:8001` (start with `docker compose up`)
- Sample data file present at `backend/data/mining_equipment.txt`

### Running a single test

```bash
python -m pytest tests/test_api.py::TestUpload::test_upload_txt -v
```

### Cleanup after tests

The clear data test is commented out by default. Uncomment `TestClear` in the test file if you want to reset Neo4j and ChromaDB after running tests.

## License

MIT
