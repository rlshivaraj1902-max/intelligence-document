from sqlalchemy import text

from app.database import engine


try:
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT version();")
        )

        version = result.fetchone()[0]

        print("Database connection successful!")
        print("PostgreSQL version:")
        print(version)

except Exception as error:
    print("Database connection failed!")
    print(error)