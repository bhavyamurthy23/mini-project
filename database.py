import os

if os.environ.get("DATABASE_URL"):
    from database_postgres import *
else:
    from database_sqlite_backup import *