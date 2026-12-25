from backend.app.services.triage_service import TriageService
from backend.app.database.session import SessionLocal
from backend.app.models.user import User


with SessionLocal() as db:

    user = db.query(User).filter(
        User.email == "test@example.com"
    ).first()

    if not user:
        raise ValueError("Create the test user first.")

    user_id = user.id


triage = TriageService()


while True:

    try:

        query = input(
            "\nEnter support ticket (or exit): "
        ).strip()

        if query.lower() == "exit":
            break

        if not query:
            continue

        result = triage.process(query, user_id)

        print("\n----- Ticket Information -----")

        print("Ticket ID:", result["ticket_id"])
        print("User ID:", user_id)
        print("Status:", result["status"])

        print("\n----- Duplicate Detection -----")

        print(result["duplicate_detection"]["status"])

        print(
            "Similarity:",
            result["duplicate_detection"]["similarity_score"]
        )

        print("\n----- Ticket Routing -----")

        print("Category:", result["routing"]["category"])

        print("Team:", result["routing"]["assigned_team"])

        print("\n----- AI Response -----")

        print("Source:", result["response_source"])

        print(result["suggested_response"])

        print("\nTicket saved successfully!")

    except KeyboardInterrupt:

        print("\nApplication closed.")
        break