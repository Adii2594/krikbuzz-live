from sqlalchemy import inspect, text

from app.db.session import engine


def main() -> None:
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        tables = sorted(inspect(connection).get_table_names())
    print(f"Database connected ({engine.dialect.name})")
    print("Tables:", ", ".join(tables) or "none")


if __name__ == "__main__":
    main()
