from app.services.gaps import STRUGGLING_BELOW, root_weak_topic


def _class_and_math(client, headers):
    meta = client.get("/meta", headers=headers).json()
    cls = next(c for c in meta["classes"] if c["name"] == "SS2 A")
    math = next(s for s in cls["subjects"] if s["code"] == "MATH")
    return cls["id"], math["id"]


def test_teacher_sees_gaps_computed_from_data(client, login):
    h = login("f.adeyemi")
    cid, sid = _class_and_math(client, h)
    r = client.get(f"/classes/{cid}/learning-gaps", params={"subject_id": sid}, headers=h)
    assert r.status_code == 200
    body = r.json()
    assert body["total_students"] == 15
    topics = {t["topic"]: t for t in body["topics"]}
    assert topics["Algebra"]["average_pct"] < topics["Statistics"]["average_pct"]
    for t in body["topics"]:
        assert 0 <= t["students_struggling"] <= t["students_assessed"] <= 15
    seen = [i for g in body["groups"] for i in g["student_ids"]]
    assert len(seen) == len(set(seen)), "a student must be in at most one group"
    assert body["groups"], "synthetic SS2 A data should produce at least one group"


def test_analytics_matches_gap_data(client, login):
    h = login("f.adeyemi")
    cid, sid = _class_and_math(client, h)
    a = client.get(f"/classes/{cid}/analytics", params={"subject_id": sid}, headers=h).json()
    assert a["total_students"] == 15 and a["demo_data"] is True
    assert sum(b["count"] for b in a["score_distribution"]) == 15
    assert 0 < a["average_pct"] < 100


def test_student_cannot_view_class_analytics(client, login):
    h = login("f.adeyemi")
    cid, sid = _class_and_math(client, h)
    r = client.get(f"/classes/{cid}/analytics", params={"subject_id": sid}, headers=login("student01"))
    assert r.status_code == 403


def test_unauthenticated_gets_401(client):
    assert client.get("/classes/1/analytics", params={"subject_id": 1}).status_code == 401


def test_student_sees_own_recommendations_only(client, login):
    me = client.get("/auth/me", headers=login("student01")).json()
    h = login("student01")
    r = client.get(f"/students/{me['student_id']}/recommendations", params={"subject_id": 1}, headers=h)
    assert r.status_code == 200
    kinds = [x["kind"] for x in r.json()]
    assert kinds[-1] in ("practice", "reassess")
    other = client.get(f"/students/{me['student_id'] + 1}/recommendations", params={"subject_id": 1}, headers=h)
    assert other.status_code == 403


def test_parent_access_limited_to_own_children(client, login):
    h = login("h.bello")
    kids = client.get("/parents/me/children", headers=h).json()
    assert len(kids) == 1
    ok = client.get(f"/students/{kids[0]['student_id']}/parent-summary", params={"subject_id": 1}, headers=h)
    assert ok.status_code == 200
    assert ok.json()["provenance"]["generated_by"] == "mock"
    stranger = client.get(f"/students/{kids[0]['student_id'] + 10}/parent-summary", params={"subject_id": 1}, headers=h)
    assert stranger.status_code == 403


def test_root_weak_topic_walks_to_foundation():
    prereqs = {2: [1], 3: [2]}  # 1 -> 2 -> 3
    scores = {1: 30.0, 2: 35.0, 3: 20.0}
    assert root_weak_topic(scores, prereqs, 3) == 1
    assert root_weak_topic({1: 80.0, 2: 35.0, 3: 20.0}, prereqs, 3) == 2
    assert root_weak_topic({1: 80.0, 2: 80.0, 3: 20.0}, prereqs, 3) == 3
    assert STRUGGLING_BELOW == 50.0
