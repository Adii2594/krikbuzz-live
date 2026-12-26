from app.services.predictions import score_completed_over


def test_prediction_locking_scoring_and_idempotency(
    client, db_session, admin_headers, fan1_headers, fan2_headers
):
    # Over 1 has not started: both fans submit predictions
    r1 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over_number": 1, "bucket": "6-10"},
        headers=fan1_headers,
    )
    assert r1.status_code == 201

    # Duplicate prediction rejected
    dup = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over_number": 1, "bucket": "0-5"},
        headers=fan1_headers,
    )
    assert dup.status_code == 409

    # Fan 2 predicts adjacent bucket 11+
    r2 = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over_number": 1, "bucket": "11+"},
        headers=fan2_headers,
    )
    assert r2.status_code == 201

    # Bowl 1st ball of Over 1 (4 runs) -> Over 1 is now LOCKED
    client.post(
        "/api/matches/demo/simulate",
        json={"action": "step", "runs": 4, "is_legal": True},
        headers=admin_headers,
    )
    late = client.post(
        "/api/matches/demo/predictions",
        json={"innings": 1, "over_number": 1, "bucket": "0-5"},
        headers=admin_headers,
    )
    assert late.status_code == 409

    # Finish Over 1: 4 + 1 + 0 + 2 + 1 + 0 = 8 runs -> actual bucket "6-10"
    for r in [1, 0, 2, 1, 0]:
        client.post(
            "/api/matches/demo/simulate",
            json={"action": "step", "runs": r, "is_legal": True},
            headers=admin_headers,
        )

    # Re-run scoring explicitly to verify idempotency (no double points!)
    second_run = score_completed_over(db_session, "demo", 1, 1)
    assert second_run is None

    # Verify leaderboard: Fan One exact (10 pts), Fan Two adjacent (3 pts)
    lb = client.get("/api/matches/demo/leaderboard").json()
    assert lb["total_participants"] == 2
    assert lb["entries"][0]["user_name"] == "Fan One"
    assert lb["entries"][0]["total_points"] == 10
    assert lb["entries"][0]["correct_predictions"] == 1
    assert lb["entries"][1]["user_name"] == "Fan Two"
    assert lb["entries"][1]["total_points"] == 3
    assert lb["entries"][1]["correct_predictions"] == 0
