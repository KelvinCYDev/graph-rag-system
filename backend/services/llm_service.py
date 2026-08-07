import httpx
import json
import logging
from config import LLM_URL, MODEL

logger = logging.getLogger(__name__)
logger.setLevel(logging.WARNING)


def call_llm(prompt, system_prompt="", max_tokens=2048):
    """Call LLM API (OpenAI-compatible)."""
    url = f"{LLM_URL}/chat/completions"

    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    logger.info(f"Calling LLM at {url} with model: {MODEL}")
    logger.debug(f"Prompt length: {len(prompt)} characters")

    try:
        resp = httpx.post(
            url,
            json={
                "model": MODEL,
                "messages": messages,
                "max_tokens": max_tokens * 4,
                "temperature": 0.1
            },
            timeout=300.0
        )

        logger.info(f"LLM response status: {resp.status_code}")

        if resp.status_code == 200:
            result = resp.json()
            message = result["choices"][0]["message"]
            
            response_text = message.get("content", "") or message.get("reasoning_content", "")
            
            finish_reason = result["choices"][0].get("finish_reason", "")
            if not response_text:
                logger.warning(f"LLM returned empty content (finish_reason: {finish_reason})")
                if finish_reason == "length":
                    logger.warning("Model hit token limit - response was truncated")
                return ""
            
            logger.info(f"LLM response length: {len(response_text)} characters")
            return response_text
        else:
            logger.error(f"LLM returned status {resp.status_code}: {resp.text[:500]}")
            return ""

    except httpx.TimeoutException:
        logger.error("LLM request timed out after 1200 seconds")
    except httpx.ConnectError as e:
        logger.error(f"Could not connect to LLM at {url}: {str(e)}")
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error calling LLM: {str(e)}")

    return ""


def extract_entities_and_relationships(text, doc_id):
    """Extract entities and relationships from text using LLM."""

    system_prompt = (
        "You are an information extraction assistant. Extract entities and relationships from text about mining, engineering, or industrial operations.\n\n"
        "Return JSON with this structure:\n"
        '{"entities": [{"name": "...", "type": "TYPE", "description": "..."}], '
        '"relationships": [{"from": "...", "from_type": "TYPE", "to": "...", "to_type": "TYPE", "type": "REL_TYPE", "description": "..."}]}\n\n'
        "Entity types: Equipment, Process, Material, Location, Person, Organization, Standard, Risk, Procedure\n"
        "Relationship types: USES, PRODUCES, LOCATED_AT, OPERATES, REQUIRES, CAUSES, FOLLOWS, MANAGED_BY\n\n"
        "For each relationship, you MUST specify from_type and to_type. Example:\n"
        '{"from": "Excavators", "from_type": "Equipment", "to": "Surface mining", "to_type": "Process", "type": "USES"}\n\n'
        "Be precise. Only extract what is explicitly stated or strongly implied."
    )

    prompt = f"Extract entities and relationships from the following text:\n\n{text[:8000]}\n\n" \
             "Return ONLY valid JSON, no markdown formatting, no explanations."

    logger.info("Sending text to LLM for entity extraction...")
    response = call_llm(prompt, system_prompt=system_prompt, max_tokens=8192)

    if not response:
        logger.warning("LLM returned empty response, retrying with shorter text...")
        shorter_prompt = f"Extract entities and relationships from the following text:\n\n{text[:4000]}\n\n" \
                        "Return ONLY valid JSON, no markdown formatting, no explanations."
        response = call_llm(shorter_prompt, system_prompt=system_prompt, max_tokens=8192)
        if not response:
            logger.error("LLM still returned empty response after retry")

    try:
        logger.info(f"Received LLM response ({len(response)} chars), attempting JSON parse...")
        response = response.strip()

        if not response:
            logger.warning("LLM returned empty response")
            return {"entities": [], "relationships": []}

        if response.startswith("```"):
            lines = response.split("\n")
            json_start = None
            json_end = None
            for i, line in enumerate(lines):
                if line.startswith("```json") or line.startswith("```"):
                    if json_start is None:
                        json_start = i + 1
                    else:
                        json_end = i
                        break
            if json_start is not None and json_end is not None:
                response = "\n".join(lines[json_start:json_end])
            elif json_start is not None:
                response = "\n".join(lines[json_start:])

        result = json.loads(response)
        entities = result.get("entities", [])
        relationships = result.get("relationships", [])

        logger.info(f"Successfully parsed JSON - {len(entities)} entities, {len(relationships)} relationships")

        return {"entities": entities, "relationships": relationships}
    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM response as JSON: {str(e)}")
        logger.debug(f"Response that failed to parse: {response[:500]}")
        return {"entities": [], "relationships": []}


def answer_question(question, context_docs, graph_context):
    """Answer a question using retrieved context from both vector store and graph."""

    system_prompt = (
        "You are an AI assistant specializing in mining, engineering, and industrial operations. "
        "Answer the user's question based on the provided context from documents and knowledge graph.\n\n"
        "Knowledge Graph Context:\n" + graph_context + "\n\n"
        "If the answer is not in the context, say so clearly. Do not make up information."
    )

    docs_context = "\n\n".join(
        [f"Document {i+1}: {doc[0][:500]}" for i, doc in enumerate(context_docs[:3])]
    )

    prompt = f"Question: {question}\n\nRelevant Document Context:\n{docs_context}\n\n" \
             "Use the information above to answer the question. Be specific and cite sources when possible."

    return call_llm(prompt, system_prompt=system_prompt, max_tokens=1024)
