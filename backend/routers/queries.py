from fastapi import APIRouter, HTTPException

from services import neo4j_service, chroma_service, llm_service

router = APIRouter()


@router.post("/ask")
async def ask_question(question: str, limit: int = 5):
    """Answer a question using both vector search and graph context."""

    if not question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    # 1. Get similar documents from ChromaDB (vector search)
    vector_results = chroma_service.search_similar(question, limit=limit)

    # 2. Get relevant graph context
    # Search for entities related to the question keywords
    graph_context = ""
    try:
        # Extract key terms from question (simple approach)
        keywords = [w for w in question.lower().split() if len(w) > 3]

        all_entities = []
        for kw in keywords[:5]:  # Limit to top 5 keywords
            entities = neo4j_service.search_entities(kw, limit=10)
            all_entities.extend(entities)

        # Deduplicate by id
        seen_ids = set()
        unique_entities = []
        for e in all_entities:
            if e["id"] not in seen_ids:
                seen_ids.add(e["id"])
                unique_entities.append(e)

        # Build graph context string
        if unique_entities:
            graph_parts = []
            for ent in unique_entities[:10]:
                graph_parts.append(
                    f"- {ent['name']} ({ent['type']}): {ent.get('description', 'N/A')}"
                )

            # Also get relationships for these entities
            driver = neo4j_service.get_driver()
            with driver.session() as session:
                for ent in unique_entities[:5]:
                    result = session.run(
                        """MATCH (e:Entity {id: $eid})-[r]->(b:Entity)
                           RETURN e.name as src, r.type as rel, b.name as tgt, 
                                  r.description as desc LIMIT 5""",
                        eid=ent["id"]
                    )
                    for record in result:
                        graph_parts.append(
                            f"- {record['src']} --[{record['rel']}]--> {record['tgt']}: "
                            f"{record.get('desc', '')}"
                        )

            graph_context = "\n".join(graph_parts)
    except Exception as e:
        pass  # Graph context error silently ignored

    # 3. Get answer from LLM combining both contexts
    try:
        answer = llm_service.answer_question(question, vector_results, graph_context)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Answer generation failed: {str(e)}")

    return {
        "question": question,
        "answer": answer,
        "vector_sources": [
            {"text": doc[:200], "metadata": meta}
            for doc, meta in vector_results
        ],
        "graph_context": graph_context,
        "graph_context_used": bool(graph_context),
        "entities_found": len(set(e["id"] for e in []))  # Will be populated if needed
    }

