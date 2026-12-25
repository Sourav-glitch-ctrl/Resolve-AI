from backend.app.database.session import SessionLocal
from backend.app.models.ticket import Ticket
from backend.app.models.user import User


class TicketRepository:

    def save_ticket(self, user_id, result):

        with SessionLocal() as db:

            try:

                user = db.get(User, user_id)

                if not user:
                    raise ValueError("User does not exist.")

                ticket = Ticket(

                    user_id=user_id,

                    organization_id=result.get("organization_id"),

                    query=result["query"],

                    ai_response=result["suggested_response"],

                    category=result["routing"]["category"],

                    assigned_team=result["routing"]["assigned_team"],

                    similarity_score=result[
                        "duplicate_detection"
                    ]["similarity_score"],

                    is_potential_duplicate=result[
                        "duplicate_detection"
                    ]["is_potential_duplicate"],

                    response_source=result["response_source"],

                    status="open",

                    is_verified=False,

                    is_escalated=False,
                )

                db.add(ticket)

                db.commit()

                db.refresh(ticket)

                return ticket.id

            except Exception:

                db.rollback()
                raise
