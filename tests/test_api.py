from app.security import hash_password, verify_password

from .conftest import register_and_login


def test_password_hashing():
    h = hash_password("correct horse")
    assert verify_password("correct horse", h)
    assert not verify_password("wrong", h)
    assert hash_password("x" * 8) != hash_password("x" * 8)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and "X-Request-ID" in r.headers


def test_register_login_me(client):
    r = client.post("/auth/register", json={"email": "Ada@Example.com", "password": "supersecret1"})
    assert r.status_code == 201
    assert r.json()["email"] == "ada@example.com"
    assert r.json()["is_admin"] is True  # first user becomes admin
    assert client.post("/auth/register", json={"email": "ada@example.com", "password": "supersecret1"}).status_code == 409
    bad = client.post("/auth/login", json={"email": "ada@example.com", "password": "nope-nope"})
    assert bad.status_code == 401
    headers, _ = register_and_login(client, "ada@example.com")
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200 and me.json()["email"] == "ada@example.com"


def test_validation_errors(client):
    assert client.post("/auth/register", json={"email": "not-an-email", "password": "supersecret1"}).status_code == 422
    assert client.post("/auth/register", json={"email": "a@b.com", "password": "short"}).status_code == 422


def test_requires_auth(client):
    assert client.get("/auth/me").status_code == 401
    assert client.get("/projects", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_refresh_flow(client):
    headers, tokens = register_and_login(client, "r@example.com")
    r = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert r.status_code == 200 and r.json()["access_token"]
    # an access token cannot be used as a refresh token
    assert client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401


def test_project_crud_and_pagination(client):
    register_and_login(client, "admin@example.com")
    headers, _ = register_and_login(client, "bola@example.com")
    ids = []
    for name in ("Website", "Mobile app", "Data pipeline"):
        r = client.post("/projects", json={"name": name}, headers=headers)
        assert r.status_code == 201
        ids.append(r.json()["id"])
    page = client.get("/projects?size=2", headers=headers).json()
    assert page["total"] == 3 and page["pages"] == 2 and len(page["items"]) == 2
    assert client.get("/projects?search=mobile", headers=headers).json()["total"] == 1
    r = client.patch(f"/projects/{ids[0]}", json={"status": "paused"}, headers=headers)
    assert r.json()["status"] == "paused"
    assert client.patch(f"/projects/{ids[0]}", json={"status": "weird"}, headers=headers).status_code == 422
    assert client.delete(f"/projects/{ids[0]}", headers=headers).status_code == 204
    assert client.get(f"/projects/{ids[0]}", headers=headers).status_code == 404


def test_free_plan_limit(client):
    register_and_login(client, "admin@example.com")
    headers, _ = register_and_login(client, "free@example.com")
    for i in range(3):
        assert client.post("/projects", json={"name": f"p{i}"}, headers=headers).status_code == 201
    assert client.post("/projects", json={"name": "p4"}, headers=headers).status_code == 402


def test_users_cannot_see_each_others_projects(client):
    register_and_login(client, "admin@example.com")
    alice, _ = register_and_login(client, "alice@example.com")
    bob, _ = register_and_login(client, "bob@example.com")
    pid = client.post("/projects", json={"name": "secret"}, headers=alice).json()["id"]
    assert client.get(f"/projects/{pid}", headers=bob).status_code == 404
    assert client.delete(f"/projects/{pid}", headers=bob).status_code == 404


def test_admin_endpoints(client):
    admin, _ = register_and_login(client, "admin@example.com")
    user, _ = register_and_login(client, "user@example.com")
    assert client.get("/admin/stats", headers=user).status_code == 403
    stats = client.get("/admin/stats", headers=admin).json()
    assert stats["users"] == 2
    users = client.get("/admin/users", headers=admin).json()
    uid = [u for u in users if u["email"] == "user@example.com"][0]["id"]
    r = client.patch(f"/admin/users/{uid}", json={"plan": "pro"}, headers=admin)
    assert r.json()["plan"] == "pro"
    client.patch(f"/admin/users/{uid}", json={"is_active": False}, headers=admin)
    assert client.get("/auth/me", headers=user).status_code == 401
