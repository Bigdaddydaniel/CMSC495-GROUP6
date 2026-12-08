from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_ticket_history_and_feedback_stay_linked():
    request = {"customer_id": "fixture", "message": "Please issue a refund"}
    response = client.post("/chat", json=request)
    assert response.status_code == 200
    chat = response.json()
    tickets = client.get("/tickets").json()["tickets"]
    ticket = next(t for t in tickets if t["ticket_id"] == chat["ticket_id"])
    assert ticket["conversation_id"] == chat["conversation_id"]
    assert ticket["customer_id"] == "fixture"
    history = client.get("/conversations/" + chat["conversation_id"]).json()
    assert [m["text"] for m in history["messages"]] == [request["message"], chat["answer"]]
    rating = client.post("/feedback", json={"conversation_id": chat["conversation_id"], "helpful": True})
    assert rating.status_code == 200
    assert rating.json()["feedback"]["helpful"] is True


def test_missing_history_and_feedback():
    assert client.get("/conversations/missing").status_code == 404
    assert client.post("/feedback", json={"conversation_id": "missing", "helpful": False}).status_code == 404


def test_invalid_chat_message():
    response = client.post("/chat", json={"customer_id": "fixture", "message": "x"})
    assert response.status_code == 422


def test_landing_page():
    assert client.get("/").status_code == 200
