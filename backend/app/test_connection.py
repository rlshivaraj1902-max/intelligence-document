from sqlalchemy import text

from app.database import engine


def main():
    print()
    print("========================================")
    print("FASTAPI DATABASE CONNECTION TEST")
    print("========================================")

    with engine.connect() as connection:

        database = connection.execute(
            text("SELECT current_database()")
        ).scalar()

        user = connection.execute(
            text("SELECT current_user")
        ).scalar()

        schema = connection.execute(
            text("SELECT current_schema()")
        ).scalar()

        search_path = connection.execute(
            text("SHOW search_path")
        ).scalar()

        resolved_table = connection.execute(
            text(
                "SELECT to_regclass('document_chunks')"
            )
        ).scalar()

        public_table = connection.execute(
            text(
                "SELECT to_regclass('public.document_chunks')"
            )
        ).scalar()

        table_data = connection.execute(
            text(
                """
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'document_chunks'
                  AND column_name = 'table_data'
                """
            )
        ).fetchall()

        print(f"Database       : {database}")
        print(f"User           : {user}")
        print(f"Current schema : {schema}")
        print(f"Search path    : {search_path}")
        print(f"Resolved table : {resolved_table}")
        print(f"Public table   : {public_table}")

        print()
        print("table_data column:")
        print(table_data)

    print()
    print("========================================")
    print("TEST COMPLETE")
    print("========================================")


if __name__ == "__main__":
    main()