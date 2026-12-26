def test_chat_auth_moderation_and_rate_limit(client, fan1_headers):
    # Unauthenticated blocked
    assert client.post("/api/matches/demo/chat", json={"text": "Hello!"}).status_code == 401

    # Abusive message rejected with HTTP 422
    blocked = client.post(
        "/api/matches/demo/chat",
        json={"text": "You are an idiot and total asshole"},
        headers=fan1_headers,
    )
    assert blocked.status_code == 422
    assert "moderation" in blocked.json()["detail"].lower()

    # Valid messages succeed up to 5 within 10 seconds
    for i in range(5):
        ok = client.post(
            "/api/matches/demo/chat",
            json={"text": f"What a cricket shot #{i + 1}!"},
            headers=fan1_headers,
        )
        assert ok.status_code == 201

    # 6th message hits Redis rate limit (HTTP 429)
    limited = client.post(
        "/api/matches/demo/chat",
        json={"text": "Message six should be rate limited"},
        headers=fan1_headers,
    )
    assert limited.status_code == 429

    # History returns only the 5 allowed messages
    history = client.get("/api/matches/demo/chat").json()
    assert history["count"] == 5
