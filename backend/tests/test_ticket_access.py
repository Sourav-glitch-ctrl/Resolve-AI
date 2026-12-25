from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.app.api.routes import tickets as routes
from backend.app.models.organization import OrganizationMember
from backend.app.models.ticket import Ticket


def test_removed_member_access():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Session = sessionmaker(bind=engine)
    Ticket.__table__.create(engine)
    OrganizationMember.__table__.create(engine)

    with Session.begin() as db:
        db.add_all([
            OrganizationMember(organization_id=10, user_id=1, role="employee"),
            OrganizationMember(organization_id=20, user_id=1, role="employee"),
            Ticket(id=1, user_id=1, organization_id=10, query="Office VPN"),
            Ticket(id=2, user_id=1, query="Personal laptop"),
            Ticket(id=3, user_id=2, organization_id=10, query="Other user"),
            Ticket(id=4, user_id=1, organization_id=20, query="Second workspace"),
        ])

    def test_db():
        with Session() as db:
            yield db

    app = FastAPI()
    app.include_router(routes.router)
    app.dependency_overrides[routes.get_db] = test_db
    app.dependency_overrides[routes.get_current_user] = lambda: SimpleNamespace(
        id=1, response_style="balanced", save_verified_to_kb=False
    )
    for service in (
        routes.get_triage_service,
        routes.get_conversation_service,
        routes.get_knowledge_service,
    ):
        app.dependency_overrides[service] = lambda: None

    with TestClient(app) as client:
        assert client.get("/tickets/1").status_code == 200
        assert client.get("/tickets/3").status_code == 404

        with Session.begin() as db:
            removed = db.query(OrganizationMember).filter_by(
                user_id=1, organization_id=10
            ).delete()
            assert removed == 1

        for method, path, body in [
            ("GET", "/tickets/1", None),
            ("PATCH", "/tickets/1", {"title": "Rename"}),
            ("GET", "/tickets/1/conversation", None),
            ("GET", "/tickets/1/attachments/1", None),
            ("POST", "/tickets/1/followup", {"query": "More details"}),
            ("POST", "/tickets/1/followup/stream", {"query": "Continue"}),
            ("GET", "/tickets/1/feedback", None),
            ("POST", "/tickets/1/feedback", {"decision": "helpful"}),
            ("DELETE", "/tickets/1", None),
            ("GET", "/tickets?organization_id=10", None),
        ]:
            response = client.request(method, path, json=body)
            assert response.status_code == 403, (method, path, response.text)

        assert client.get("/tickets/2").status_code == 200
        assert client.get("/tickets/4").status_code == 200
        assert [t["id"] for t in client.get("/tickets").json()] == [2]

    engine.dispose()
