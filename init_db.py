
from pathlib import Path
from database import get_db_connection

BASE_DIR = Path(__file__).resolve().parent
schema_path = BASE_DIR / "schema.sql"
with open(schema_path, "r") as file:
    schema = file.read()
connection = get_db_connection()
connection.executescript(schema)
connection.close()
print("Database and tables created successfully!")
