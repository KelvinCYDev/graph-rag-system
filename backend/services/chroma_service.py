import chromadb
from chromadb.config import Settings
from config import CHROMA_HOST, CHROMA_PORT
import logging

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)

client = None


def get_client():
    """Get ChromaDB client with retry logic."""
    global client
    if client is not None:
        return client

    import time
    for attempt in range(30):
        try:
            logger.debug(f"Attempting to connect to ChromaDB {CHROMA_HOST}:{CHROMA_PORT} (attempt {attempt + 1}/30)...")
            client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT, settings=Settings(anonymized_telemetry=False))
            # Verify connection by getting collections
            client.list_collections()
            logger.debug("Successfully connected to ChromaDB")
            return client
        except Exception as e:
            logger.warning(f"Failed to connect to ChromaDB (attempt {attempt + 1}/30): {str(e)}")
            if attempt < 29:
                time.sleep(2)
            else:
                raise RuntimeError(f"Could not connect to ChromaDB after 30 attempts. Last error: {str(e)}")


def get_or_create_collection(name="documents"):
    """Get or create a ChromaDB collection."""
    logger.debug(f"Getting/creating collection: {name}")
    client = get_client()
    try:
        return client.get_collection(name)
    except Exception as e:
        logger.debug(f"Collection '{name}' not found, creating new one...")
        return client.create_collection(name)


def _get_embedding(text):
    """Get embedding from LLM (OpenAI-compatible API)."""
    import httpx
    import os

    lm_url = os.getenv("LLM_URL", "http://host.docker.internal:1234/v1")
    embedding_model = os.getenv("EMBEDDING_MODEL", "nomic-embed-text")

    logger.debug(f"Requesting embedding from LLM at {lm_url} using model: {embedding_model}")
    logger.debug(f"Text length for embedding: {len(text)} characters")

    try:
        resp = httpx.post(
            f"{lm_url}/embeddings",
            json={
                "model": embedding_model,
                "input": text
            },
            timeout=30.0
        )
        
        if resp.status_code == 200:
            result = resp.json()
            embedding = result["data"][0]["embedding"]
            logger.debug(f"Successfully got embedding with {len(embedding)} dimensions")
            return embedding
        else:
            logger.error(f"LLM returned status {resp.status_code}: {resp.text[:200]}")
            raise Exception(f"LLM error: {resp.status_code} - {resp.text[:200]}")
            
    except httpx.TimeoutException:
        logger.error("LLM request timed out after 30 seconds")
    except httpx.ConnectError as e:
        logger.error(f"Could not connect to LLM at {lm_url}: {str(e)}")
    except Exception as e:
        logger.error(f"Error getting embedding from LLM: {str(e)}")


def add_document_embedding(text, doc_id, metadata=None):
    """Add a text chunk with its embedding to ChromaDB."""
    logger.debug(f"Adding document chunk to ChromaDB - doc_id: {doc_id}, text length: {len(text)}")
    collection = get_or_create_collection()

    embedding = _get_embedding(text)

    if metadata is None:
        metadata = {}
    metadata["doc_id"] = doc_id

    try:
        collection.add(
            documents=[text],
            embeddings=[embedding],
            metadatas=[metadata],
            ids=[f"{doc_id}:{len(collection.get()['ids'])}"]
        )
        logger.debug(f"Successfully added chunk to ChromaDB")
    except Exception as e:
        logger.error(f"Failed to add chunk to ChromaDB: {str(e)}")
        raise


def search_similar(query, limit=5):
    """Search for similar documents using vector similarity."""
    logger.debug(f"Searching ChromaDB for query: '{query[:50]}...' (limit: {limit})")
    collection = get_or_create_collection()

    query_embedding = _get_embedding(query)

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=limit,
            include=["documents", "metadatas"]
        )

        result_list = list(zip(
            results["documents"][0],
            results["metadatas"][0]
        ))
        logger.debug(f"Found {len(result_list)} similar documents")
        return result_list
    except Exception as e:
        logger.error(f"Error searching ChromaDB: {str(e)}")
        return []
        
        
def clear_all():
    """Delete the entire ChromaDB collection."""
    try:
        client = get_client()
        # Delete the default "documents" collection and recreate it
        client.delete_collection("documents")
        logger.info("ChromaDB 'documents' collection deleted")
    except Exception as e:
        logger.error(f"Error clearing ChromaDB: {str(e)}")
        raise
