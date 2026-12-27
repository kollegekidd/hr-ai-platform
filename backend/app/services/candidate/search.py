import asyncio
from functools import lru_cache
from uuid import uuid5, NAMESPACE_URL
from qdrant_client import AsyncQdrantClient, models
from app.config.settings import settings
from app.services.ai_engine import AIEngineClient

INDEX = "hr_resume_e5_small_v1"
lock = asyncio.Lock()

@lru_cache
def store():
    return AsyncQdrantClient(location=settings.qdrant_url, check_compatibility=False)

def passages(candidates):
    items = {}
    for candidate in candidates:
        text = " ".join((", ".join(candidate.skills) + " " + candidate.resume_text).split())
        parts = [text[i:i+420] for i in range(0, len(text), 350) if i == 0 or i+70 < len(text)]
        for part in parts:
            key = str(uuid5(NAMESPACE_URL, f"{INDEX}/{candidate.id}/{part}"))
            items[key] = (candidate.id, part)
    return items

async def search(candidates, query):
    items = passages(candidates)
    db = store()
    client = AIEngineClient()
    async with lock:
        if not await db.collection_exists(INDEX):
            await db.create_collection(INDEX, vectors_config=models.VectorParams(
                size=384, distance=models.Distance.COSINE))
        known = set()
        offset = None
        while True:
            page, offset = await db.scroll(INDEX, limit=256, offset=offset,
                                           with_payload=False, with_vectors=False)
            known.update(str(p.id) for p in page)
            if offset is None:
                break
        obsolete = known - items.keys()
        if obsolete:
            await db.delete(INDEX, points_selector=models.PointIdsList(points=list(obsolete)))
        if not items:
            return []
        missing = list(items.keys() - known)
        for i in range(0,len(missing),12):
            keys = missing[i:i+12]
            vectors = await client.embeddings([items[k][1] for k in keys])
            await db.upsert(INDEX, points=[
                models.PointStruct(id=k, vector=v, payload={"candidate": items[k][0]})
                for k,v in zip(keys,vectors,strict=True)])
        vector, = await client.embeddings([query], query=True)
        results = await db.query_points_groups(INDEX, query=vector, group_by="candidate",
                                                group_size=1, limit=20, with_payload=False)
        return [{"id":items[str(g.hits[0].id)][0], "excerpt":items[str(g.hits[0].id)][1]}
                for g in results.groups if str(g.hits[0].id) in items]
