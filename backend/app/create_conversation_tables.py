from app import chunk_models, conversation_models, models
from app.database import Base, engine


def main() -> None:
    Base.metadata.create_all(bind=engine)
    print("Conversation tables created successfully.")
    print("- conversations")
    print("- conversation_messages")


if __name__ == "__main__":
    main()