from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Graph RAG Demo", version="1.0.01")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import routers
from routers import documents

app.include_router(documents.router, prefix="/api/documents", tags=["documents"])

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "graph-rag-backend"}
