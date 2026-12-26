def test_matches_and_scoreboard_exact_math(client, admin_headers):
    # Deterministic sequence:
    # 1) 4 runs (legal)
    # 2) wide (1 extra, illegal)
    # 3) no_ball + 2 bat runs (3 total, illegal)
    # 4) 6 runs (legal)
    # 5) wicket (legal)
    deliveries = [
        {"action": "step", "runs": 4, "extras": 0, "wickets": 0, "is_legal": True},
        {"action": "step", "runs": 0, "extras": 1, "extra_type": "wide", "wickets": 0, "is_legal": False},
        {"action": "step", "runs": 2, "extras": 1, "extra_type": "no_ball", "wickets": 0, "is_legal": False},
        {"action": "step", "runs": 6, "extras": 0, "wickets": 0, "is_legal": True},
        {"action": "step", "runs": 0, "extras": 0, "wickets": 1, "is_legal": True, "wicket_kind": "bowled"},
    ]
    for idx, d in enumerate(deliveries, start=1):
        resp = client.post("/api/matches/demo/simulate", json=d, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["latest_seq"] == idx

    # Total runs = 4 + 1 + 3 + 6 + 0 = 14
    # Total wickets = 1
    # Legal balls = 3 (0.3 overs) -> run rate = 14 * 6 / 3 = 28.0
    detail = client.get("/api/matches/demo").json()
    sb = detail["scoreboard"]
    assert sb["total_runs"] == 14
    assert sb["total_wickets"] == 1
    assert sb["legal_balls"] == 3
    assert sb["overs_display"] == "0.3"
    assert sb["extras_total"] == 2
    assert sb["run_rate"] == 28.0

    # Ball replay API with since=2 returns seq 3, 4, 5 in ascending order
    balls_res = client.get("/api/matches/demo/balls?since=2").json()
    assert balls_res["count"] == 3
    assert [b["seq"] for b in balls_res["balls"]] == [3, 4, 5]
    assert balls_res["balls"][0]["extra_type"] == "no_ball"
