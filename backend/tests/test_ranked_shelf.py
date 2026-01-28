"""Integration tests for ranked shelf endpoint."""

AUTH = {"Authorization": "Bearer dev-token"}


async def _add_book(client, title, author, tags=None, priority=3):
    return await client.post(
        "/api/v1/books",
        headers=AUTH,
        json={
            "title": title,
            "author": author,
            "tags": tags or [],
            "user_priority": priority,
        },
    )


async def _submit_mood(client, emoji="😊", text=None):
    return await client.post(
        "/api/v1/mood",
        headers=AUTH,
        json={"emoji": emoji, "text": text},
    )


async def test_ranked_shelf_without_mood(client):
    """Without mood, ranked=true returns books without scores."""
    await _add_book(client, "Test Book", "Author")
    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert data["mood_context"] is None
    assert data["books"][0]["rank"] is None


async def test_ranked_shelf_with_mood(client):
    """With mood, ranked=true returns books with scores."""
    await _add_book(client, "Calm Book", "Author", tags=["meditation"])
    await _add_book(client, "Intense Book", "Author", tags=["thriller"])
    await _submit_mood(client, "😌")
    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 2
    assert data["mood_context"] is not None
    assert data["books"][0]["rank"] == 1
    assert data["books"][0]["final_score"] is not None
    assert data["books"][0]["score_breakdown"] is not None
    assert data["books"][0]["weighted_breakdown"] is not None
    assert data["books"][0]["top_factor"] is not None


async def test_ranked_shelf_has_mood_context(client):
    """Mood context includes emoji and timestamp."""
    await _add_book(client, "Book", "Author")
    await _submit_mood(client, "😤", "stressed out")
    resp = await client.get("/api/v1/books?ranked=true", headers=AUTH)
    data = resp.json()
    ctx = data["mood_context"]
    assert ctx["last_mood"] == "😤"
    assert ctx["checked_in_at"] is not None


async def test_unranked_shelf_unchanged(client):
    """Without ranked param, shelf behaves as before."""
    await _add_book(client, "Test", "Author")
    resp = await client.get("/api/v1/books", headers=AUTH)
    assert resp.status_code == 200
    data = resp.json()
    assert "books" in data
    assert "total" in data
    # Unranked response doesn't have mood_context
    assert data.get("mood_context") is None


async def test_ranked_with_status_filter(client):
    """Ranked mode respects status filter."""
    await _add_book(client, "Reading Book", "Author", tags=["fiction"])
    resp1 = await client.get("/api/v1/books", headers=AUTH)
    book_id = resp1.json()["books"][0]["id"]

    await client.patch(
        f"/api/v1/books/{book_id}",
        headers=AUTH,
        json={"status": "reading"},
    )

    await _add_book(client, "Want Book", "Author", tags=["science"])
    await _submit_mood(client, "🤓")

    resp = await client.get(
        "/api/v1/books?status=want_to_read&ranked=true", headers=AUTH
    )
    data = resp.json()
    assert data["total"] == 1
    assert data["books"][0]["title"] == "Want Book"
