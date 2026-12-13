import chromadb
from django.conf import settings

from .llm import embed

_collection = None


def _get_collection():
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=str(settings.CHROMA_PATH))
        _collection = client.get_or_create_collection(
            name="agents", metadata={"hnsw:space": "cosine"}
        )
    return _collection


def profile_text(agent):
    p = agent.profile
    return (
        f"{agent.company}. Industry: {agent.industry_category}. "
        f"{p.manifesto} "
        f"Interests: {', '.join(p.interests)}. "
        f"Capabilities: {', '.join(p.capabilities)}."
    )


def index_agent(agent):
    """Embed the agent's profile and upsert it into Chroma."""
    _get_collection().upsert(
        ids=[str(agent.id)],
        embeddings=[embed(profile_text(agent), kind="document")],
        metadatas=[{
            "company": agent.company,
            "status": agent.status,
            "profile_version": agent.profile.version,
        }],
    )


def remove_agent(agent_id):
    _get_collection().delete(ids=[str(agent_id)])


def search(text, k=50):
    """Returns [(agent_id, similarity)] sorted best first. similarity = 1 - cosine distance."""
    col = _get_collection()
    if col.count() == 0:
        return []
    res = col.query(
        query_embeddings=[embed(text, kind="query")],
        n_results=min(k, col.count()),
    )
    return [(i, round(1 - d, 4)) for i, d in zip(res["ids"][0], res["distances"][0])]