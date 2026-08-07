# Graph RAG System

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
                       │  Local LLM   │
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

## License

MIT
