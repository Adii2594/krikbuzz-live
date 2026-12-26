def test_health_endpoint(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"
    assert data["redis"] == "connected"


def test_signup_login_and_me(client):
    signup_resp = client.post(
        "/api/auth/signup",
        json={"name": "Rohit Fan", "email": "rohit@example.com", "password": "StrongPassword123!"},
    )
    assert signup_resp.status_code == 201
    token = signup_resp.json()["access_token"]
    assert signup_resp.json()["user"]["role"] == "fan"

    # Duplicate email rejected
    dup_resp = client.post(
        "/api/auth/signup",
        json={"name": "Rohit Fan", "email": "rohit@example.com", "password": "StrongPassword123!"},
    )
    assert dup_resp.status_code == 409

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "rohit@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    # Valid login works
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "rohit@example.com", "password": "StrongPassword123!"},
    )
    assert login_resp.status_code == 200
    assert login_resp.json()["access_token"]

    # /me requires valid JWT
    assert client.get("/api/auth/me").status_code == 401
    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "rohit@example.com"


def test_admin_permissions_enforced_server_side(client, fan1_headers, admin_headers):
    # Unauthenticated blocked
    assert client.post("/api/matches/demo/simulate", json={"action": "step"}).status_code == 401
    assert client.get("/api/admin/overview").status_code == 401

    # Fan blocked with 403
    assert (
        client.post("/api/matches/demo/simulate", json={"action": "step"}, headers=fan1_headers).status_code
        == 403
    )
    assert client.get("/api/admin/overview", headers=fan1_headers).status_code == 403

    # Admin allowed
    admin_resp = client.post("/api/matches/demo/simulate", json={"action": "step"}, headers=admin_headers)
    assert admin_resp.status_code == 200
    assert admin_resp.json()["latest_seq"] == 1
