
import sqlite3

from pathlib import Path


DB_PATH = Path("resources/pipelineguard_vectors.db")


def main():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Vector database not found: {DB_PATH}"
        )

    connection = sqlite3.connect(DB_PATH)

    try:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
            """
        ).fetchall()

        print("\nDATABASE TABLES")
        print("=" * 70)

        for (table_name,) in tables:
            print(table_name)

        # Identify the table containing document IDs.
        for (table_name,) in tables:
            columns = connection.execute(
                f'PRAGMA table_info("{table_name}")'
            ).fetchall()

            column_names = [
                column[1] for column in columns
            ]

            if "document_id" not in column_names:
                continue

            print(f"\nDOCUMENTS FROM: {table_name}")
            print("=" * 70)

            rows = connection.execute(
                f'''
                SELECT DISTINCT document_id
                FROM "{table_name}"
                ORDER BY document_id
                '''
            ).fetchall()

            for index, (document_id,) in enumerate(
                rows, start=1
            ):
                print(f"{index}. {document_id}")

    finally:
        connection.close()


if __name__ == "__main__":
    main()
