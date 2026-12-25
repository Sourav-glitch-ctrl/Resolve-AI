from sqlalchemy import text

from backend.app.database.session import engine


with engine.connect() as connection:

    database = connection.execute(
        text("SELECT current_database()")
    ).scalar()

    version = connection.execute(
        text("SELECT version()")
    ).scalar()

    vector_version = connection.execute(
        text("""
            SELECT extversion
            FROM pg_extension
            WHERE extname = 'vector'
        """)
    ).scalar()

    if not vector_version:
        raise RuntimeError("pgvector is not enabled.")

    print("Database connected successfully!")
    print("Database:", database)
    print("PostgreSQL:", version)
    print("pgvector version:", vector_version)