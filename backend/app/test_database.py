from sqlalchemy import text

from app.database import Base, engine
from app.models import Document
from app.chunk_models import DocumentChunk


print("Creating database tables...")


Base.metadata.create_all(bind=engine)


print("Database tables created successfully!")


with engine.connect() as connection:

    result = connection.execute(
        text("SELECT version();")
    )

    print("PostgreSQL version:")
    print(result.scalar())


print("")


with engine.connect() as connection:

    result = connection.execute(
        text(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'public'
            ORDER BY table_name;
            """
        )
    )

    print("Database tables:")

    for row in result:

        print("-", row[0])