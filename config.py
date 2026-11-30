# config.py
import os
if os.environ.get("AIRFLOW_HOME"):
    DB_HOST = "host.docker.internal"
else:
    DB_HOST = "localhost"

DB_URL = f"postgresql://postgres:admin@{DB_HOST}:5432/Shopease"
LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
LOG_FILE = "logs/etl_pipeline.log"

os.makedirs("logs", exist_ok=True)