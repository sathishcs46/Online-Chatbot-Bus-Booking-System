"""Configuration. DB_BACKEND = 'mysql' (default, for deployment) or 'sqlite' (testing only)."""
import os
DB_BACKEND = os.environ.get("DB_BACKEND", "mysql").lower()
MYSQL = dict(
    host=os.environ.get("MYSQL_HOST", "localhost"),
    user=os.environ.get("MYSQL_USER", "root"),
    password=os.environ.get("MYSQL_PASSWORD", ""),
    database=os.environ.get("MYSQL_DB", "busbot"),
)
SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(os.path.dirname(__file__), "busbot_test.db"))
SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key")
