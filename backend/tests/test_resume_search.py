from types import SimpleNamespace
import pytest
from qdrant_client import AsyncQdrantClient
from app.services.candidate import search
from app.services.candidate.resume_ai import draft


def test_draft():
    obj = draft({"text": "Anna Test\n15+ years Python",
                 "answer": '{"full_name":"Anna Test","skills":["Python","Rust"],"experience_years":"15+"}'})
    assert obj["experience_years"] == 15
    assert obj["skills"] == ["Python"]
    assert not obj["email"] and obj["warnings"]
    assert draft({"text":"example@example.org","answer":"invalid"})["email"] == "example@example.org"


@pytest.mark.asyncio
async def test_refresh(monkeypatch):
    db = AsyncQdrantClient(":memory:")
    monkeypatch.setattr(search, "store", lambda: db)
    calls = []

    async def embeddings(self, texts, query=False):
        if not query:
            calls.extend(texts)
        return [[1.,0.] + [0.]*382 if "курьер" in t or query else [0.,1.] + [0.]*382 for t in texts]

    monkeypatch.setattr(search.AIEngineClient,"embeddings",embeddings)
    row = SimpleNamespace(id=1, skills=[], resume_text="Планировал маршруты курьеров")
    assert (await search.search([row],"доставка"))[0]["excerpt"] == row.resume_text
    await search.search([row],"доставка")
    assert len(calls) == 1
    row.resume_text = "Разрабатывал сайт"
    assert (await search.search([row],"сайт"))[0]["excerpt"] == row.resume_text
    assert await search.search([], "сайт") == []
    assert (await db.count(search.INDEX)).count == 0
    await db.close()
