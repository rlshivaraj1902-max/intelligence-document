from sqlalchemy import text

from app.database import Base, engine
from app.models import Document


print("Creating database tables...")

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")

with engine.connect() as connection:
    result = connection.execute(
        text("SELECT version();")
    )

    print("PostgreSQL version:")
    print(result.scalar())