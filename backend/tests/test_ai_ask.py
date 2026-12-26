def test_ask_the_match_grounded_answers(client, admin_headers):
    # Record 3 deterministic deliveries
    for r, w in [(4, 0), (6, 0), (0, 1)]:
        client.post(
            "/api/matches/demo/simulate",
            json={"action": "step", "runs": r, "wickets": w, "is_legal": True, "wicket_kind": "caught"},
            headers=admin_headers,
        )

    # Top scorer question
    top = client.post("/api/matches/demo/ask", json={"question": "Who is the top scorer?"}).json()
    assert "10 runs" in top["answer"]
    assert "IND Batter 1" in top["answer"]

    # Wickets fallen question
    wkts = client.post("/api/matches/demo/ask", json={"question": "How many wickets have fallen?"}).json()
    assert "1 wicket" in wkts["answer"]

    # Run rate question (10 runs in 3 balls -> 20.0)
    crr = client.post("/api/matches/demo/ask", json={"question": "What is the current run rate?"}).json()
    assert "20.0" in crr["answer"]

    # Out-of-scope question must explicitly say match data does not contain the answer
    weather = client.post(
        "/api/matches/demo/ask",
        json={"question": "What is the weather forecast tomorrow?"},
    ).json()
    assert "does not contain" in weather["answer"].lower()
