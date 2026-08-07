from fastapi import APIRouter, UploadFile, File, HTTPException
import os
import uuid
import logging

from services import neo4j_service, chroma_service, llm_service, document_service
from config import UPLOAD_DIR

logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

handler = logging.StreamHandler()
handler.setLevel(logging.DEBUG)
formatter = logging.Formatter('[%(asctime)s] %(levelname)s: %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
handler.setFormatter(formatter)
logger.addHandler(handler)

router = APIRouter()


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document for ingestion into the knowledge graph."""

    logger.info("=" * 60)
    logger.info("UPLOAD PROCESS STARTED")
    logger.info(f"Filename: {file.filename}")
    logger.info(f"Content-Type: {file.content_type}")

    # Step 1: Save uploaded file
    logger.info("Step 1: Saving uploaded file...")
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        file_ext = os.path.splitext(file.filename)[1]
        unique_name = f"{uuid.uuid4().hex}{file_ext}"
        file_path = os.path.join(UPLOAD_DIR, unique_name)

        content = await file.read()
        logger.info(f"  File size: {len(content)} bytes")

        with open(file_path, "wb") as buffer:
            buffer.write(content)

        if os.path.exists(file_path):
            logger.info(f"  File saved to: {file_path}")
        else:
            raise Exception("File was not written successfully")

    except Exception as e:
        logger.error(f"  ERROR saving file: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to save file: {str(e)}")

    # Step 2: Extract text from document
    logger.info("Step 2: Extracting text from document...")
    try:
        full_text, chunks = document_service.process_document(file_path, file.filename)

        if not full_text:
            logger.error("  ERROR: Could not extract text from this file type")
            raise HTTPException(status_code=400, detail="Could not extract text from this file type. Supported: PDF, DOCX, XLSX, TXT")

        logger.info(f"  Text extracted: {len(full_text)} characters")
        logger.info(f"  Number of chunks: {len(chunks)}")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"  ERROR extracting text: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to extract text: {str(e)}")

    # Step 3: Add document node to Neo4j
    logger.info("Step 3: Adding document node to Neo4j...")
    try:
        doc_record = neo4j_service.add_document(
            filename=file.filename,
            doc_type=os.path.splitext(file.filename)[1][1:],
            content_preview=full_text[:200],
            file_path=file_path
        )

        if not doc_record:
            raise Exception("Failed to create document record in Neo4j")

        logger.info(f"  Document node created: {doc_record['d'].get('id', 'unknown')}")

    except Exception as e:
        logger.error(f"  ERROR adding document to Neo4j: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add document to Neo4j: {str(e)}")

    doc_id = f"doc:{file.filename}"

    # Step 4: Extract entities and relationships using LLM
    logger.info("Step 4: Extracting entities and relationships via LLM...")
    try:
        logger.info(f"  Sending text to LLM (first 200 chars): {full_text[:200]}...")
        extraction = llm_service.extract_entities_and_relationships(full_text, doc_id)

        entities_count = len(extraction.get("entities", []))
        relationships_count = len(extraction.get("relationships", []))

        logger.info(f"  Entities extracted: {entities_count}")
        logger.info(f"  Relationships extracted: {relationships_count}")

        if entities_count > 0:
            logger.info(f"  Sample entities: {[e['name'] for e in extraction['entities'][:3]]}")
        if relationships_count > 0:
            logger.info(f"  Sample relationships: {[(r['from'], r.get('type', ''), r['to']) for r in extraction['relationships'][:3]]}")

    except Exception as e:
        logger.error(f"  ERROR extracting entities/relationships: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Entity extraction failed: {str(e)}")

    entities_added = 0
    relationships_added = 0

    # Step 5: Add entities to Neo4j
    logger.info("Step 5: Adding extracted entities to Neo4j...")
    try:
        for entity in extraction.get("entities", []):
            neo4j_service.add_entity(
                name=entity["name"],
                entity_type=entity.get("type", "Unknown"),
                description=entity.get("description", ""),
                source_doc_id=doc_id
            )
            entities_added += 1

        logger.info(f"  Entities added to Neo4j: {entities_added}")

    except Exception as e:
        logger.error(f"  ERROR adding entities to Neo4j: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add entities: {str(e)}")

    # Step 6: Add relationships to Neo4j
    logger.info("Step 6: Adding extracted relationships to Neo4j...")
    try:
        for rel in extraction.get("relationships", []):
            from_name = rel["from"]
            to_name = rel["to"]
            
            # Use from_type/to_type from LLM if available, otherwise look up in Neo4j
            from_type = rel.get("from_type") or neo4j_service.lookup_entity_type(from_name)
            to_type = rel.get("to_type") or neo4j_service.lookup_entity_type(to_name)
            
            # If still unknown, default to Unknown (but this is rare now)
            if not from_type:
                from_type = "Unknown"
            if not to_type:
                to_type = "Unknown"

            neo4j_service.add_relationship(
                from_name=from_name,
                from_type=from_type,
                to_name=to_name,
                to_type=to_type,
                rel_type=rel.get("type", "RELATED_TO"),
                description=rel.get("description", ""),
                source_doc_id=doc_id
            )
            relationships_added += 1

        logger.info(f"  Relationships added to Neo4j: {relationships_added}")

    except Exception as e:
        logger.error(f"  ERROR adding relationships to Neo4j: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to add relationships: {str(e)}")

    # Step 7: Add text chunks to ChromaDB for vector search
    logger.info("Step 7: Indexing text chunks in ChromaDB...")
    try:
        for i, chunk in enumerate(chunks):
            chroma_service.add_document_embedding(
                text=chunk,
                doc_id=doc_id,
                metadata={"filename": file.filename}
            )

        logger.info(f"  Chunks indexed in ChromaDB: {len(chunks)}")

    except Exception as e:
        logger.error(f"  ERROR indexing chunks in ChromaDB: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to index chunks: {str(e)}")

    # All steps completed successfully
    logger.info("=" * 60)
    logger.info("UPLOAD PROCESS COMPLETED SUCCESSFULLY")
    logger.info(f"Summary: {entities_added} entities, {relationships_added} relationships, {len(chunks)} chunks")
    logger.info("=" * 60)

    return {
        "status": "success",
        "filename": file.filename,
        "doc_id": doc_id,
        "entities_extracted": entities_added,
        "relationships_extracted": relationships_added,
        "chunks_indexed": len(chunks),
        "full_text_length": len(full_text)
    }


@router.get("/graph")
async def get_graph(limit: int = 100):
    """Get graph data for visualization."""
    try:
        return neo4j_service.get_graph_data(limit)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    
@router.delete("/clear")
async def clear_all_data():
    """Clear all data from Neo4j and ChromaDB."""
    try:
        neo4j_service.clear_all()
        chroma_service.clear_all()
        return {"status": "success", "message": "All data cleared from Neo4j and ChromaDB"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
