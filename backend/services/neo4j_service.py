from neo4j import GraphDatabase
from config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD

driver = None


def get_driver():
    global driver
    if driver is None:
        driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    return driver


def close_driver():
    global driver
    if driver:
        driver.close()
        driver = None


def init_database():
    """Initialize Neo4j with constraints and indexes."""
    drv = get_driver()
    with drv.session() as session:
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE")
        session.run("CREATE CONSTRAINT IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE")
        session.run("CREATE INDEX IF NOT EXISTS FOR (e:Entity) ON (e.name)")
        session.run("CREATE INDEX IF NOT EXISTS FOR (d:Document) ON (d.filename)")
    # Neo4j database initialized silently


def lookup_entity_type(name):
    """Look up the type of an entity by name. Returns None if not found."""
    drv = get_driver()
    with drv.session() as session:
        result = session.run(
            """MATCH (e:Entity) WHERE e.name = $name RETURN e.type LIMIT 1""",
            name=name
        )
        record = result.single()
        if record:
            return record["e.type"]
    return None


def add_entity(name, entity_type, description="", source_doc_id=""):
    """Add or merge an entity node."""
    drv = get_driver()
    with drv.session() as session:
        entity_id = f"{entity_type}:{name}"
        result = session.run(
            """MERGE (e:Entity {id: $entity_id})
               SET e.name = $name, e.type = $type, e.description = $description
               WITH e
               OPTIONAL MATCH (d:Document {id: $doc_id})
               FOREACH (_ IN CASE WHEN d IS NOT NULL THEN [1] ELSE [] END |
                   CREATE (e)-[:MENTIONED_IN]->(d))""",
            entity_id=entity_id,
            name=name,
            type=entity_type,
            description=description,
            doc_id=source_doc_id
        )
        return result.consume().counters.nodes_created


def add_relationship(from_name, from_type, to_name, to_type,
                     rel_type, description="", source_doc_id=""):
    """Add a relationship between two entities. Creates entity nodes if they don't exist."""
    drv = get_driver()
    with drv.session() as session:
        from_id = f"{from_type}:{from_name}"
        to_id = f"{to_type}:{to_name}"
        rel_label = rel_type.upper().replace(" ", "_")

        result = session.run(
            f"MERGE (a:Entity {{id: $from_id}}) "
            f"SET a.name = $from_name, a.type = $from_type "
            f"MERGE (b:Entity {{id: $to_id}}) "
            f"SET b.name = $to_name, b.type = $to_type "
            f"MERGE (a)-[r:{rel_label}]->(b) "
            f"SET r.description = $description, r.source_doc_id = $doc_id "
            f"RETURN count(r) as count",
            from_id=from_id,
            from_name=from_name,
            from_type=from_type,
            to_id=to_id,
            to_name=to_name,
            to_type=to_type,
            description=description,
            doc_id=source_doc_id
        )
        record = result.single()
        return record["count"] if record else 0


def add_document(filename, doc_type, content_preview="", file_path=""):
    """Add a document node."""
    drv = get_driver()
    doc_id = f"doc:{filename}"
    with drv.session() as session:
        result = session.run(
            """MERGE (d:Document {id: $doc_id})
               SET d.filename = $filename, d.type = $type, 
                   d.content_preview = $preview, d.file_path = $path
               RETURN d""",
            doc_id=doc_id,
            filename=filename,
            type=doc_type,
            preview=content_preview[:500],
            path=file_path
        )
        return result.single()

def get_graph_data(limit=100):
    """Get graph data for visualization."""
    drv = get_driver()
    with drv.session() as session:
        # Get all entities (including isolated ones without relationships)
        result = session.run(
            """MATCH (e:Entity)
               RETURN e LIMIT $limit""",
            limit=limit
        )

        nodes = {}
        for record in result:
            node = record["e"]
            node_id = dict(node)["id"]
            if node_id not in nodes:
                nodes[node_id] = {
                    "id": node_id,
                    "name": dict(node).get("name", ""),
                    "type": dict(node).get("type", "Unknown"),
                    "description": dict(node).get("description", "")
                }

        # Get all relationships
        rel_result = session.run(
            """MATCH path = (a:Entity)-[r]->(b:Entity)
               RETURN a, r, b LIMIT $limit""",
            limit=limit
        )

        relationships = []
        for record in rel_result:
            a = dict(record["a"])
            b = dict(record["b"])
            rel = record["r"]
            relationships.append({
                "id": f"{a['id']}-->{b['id']}",
                "source": a["id"],
                "target": b["id"],
                "type": rel.type,
                "description": dict(rel).get("description", "")
            })

        return {"nodes": list(nodes.values()), "relationships": relationships}


def search_entities(search_term, limit=20):
    """Search entities by name or type."""
    drv = get_driver()
    with drv.session() as session:
        result = session.run(
            """MATCH (e:Entity)
               WHERE e.name =~ ('.*' + $term + '.*') OR e.type =~ ('.*' + $term + '.*')
               RETURN e LIMIT $limit""",
            term=search_term,
            limit=limit
        )
        return [
            {
                "id": dict(r["e"])["id"],
                "name": dict(r["e"]).get("name", ""),
                "type": dict(r["e"]).get("type", ""),
                "description": dict(r["e"]).get("description", "")
            } for r in result
        ]
    

def clear_all():
    """Delete all nodes and relationships from Neo4j."""
    drv = get_driver()
    with drv.session() as session:
        # Delete all relationships first (can't delete nodes with relationships)
        session.run("MATCH ()-[r]->() DELETE r")
        # Delete all remaining nodes (Entity and Document)
        session.run("MATCH (n) DELETE n")
    # Neo4j database cleared silently