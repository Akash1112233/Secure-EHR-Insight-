# import os
# import pandas as pd
# from sqlalchemy import create_engine, text
# from dotenv import load_dotenv
# from pathlib import Path

# def ingest_data():
#     # Load environment variables
#     load_dotenv()
    
#     # 1. Dynamically resolve project root based on this script's location
#     script_dir = Path(__file__).resolve().parent       # .../live-FDE-2/scripts
#     project_root = script_dir.parent                   # .../live-FDE-2
    
#     # 2. Build absolute paths to data and schema
#     csv_path = project_root / 'data' / 'MIMIC_IV_Trasncript.csv'
#     schema_path = project_root / 'src' / 'database' / 'schema.sql'
    
#     # Verify the file actually exists before trying to read it
#     if not csv_path.exists():
#         raise FileNotFoundError(f"CRITICAL: Could not find dataset at {csv_path}")
        
#     db_url = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
#     engine = create_engine(db_url)
    
#     print(f"Executing schema setup from:\n  {schema_path}")
#     with engine.begin() as conn:
#         with open(schema_path, 'r') as file:
#             conn.execute(text(file.read()))
            
#     print(f"Loading clinical data from:\n  {csv_path}")
#     df = pd.read_csv(csv_path)
#     # Replace NaN/NaT with None so SQLAlchemy inserts SQL NULLs instead of breaking
#     df = df.where(pd.notnull(df), None)
    
#     print(f"Ingesting {len(df)} records into remote AWS PostgreSQL instance...")
#     df.to_sql('patient_encounters', engine, if_exists='append', index=False)
    
#     print("✅ Baseline legacy data ingestion complete.")

# if __name__ == "__main__":
#     ingest_data()


import os
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, text


def ingest_data():
    script_dir = Path(__file__).resolve().parent
    project_root = script_dir.parent

    load_dotenv(project_root / ".env")

    csv_path = project_root / "data" / "MIMIC_IV_Trasncript.csv"
    schema_path = project_root / "src" / "database" / "schema.sql"

    if not csv_path.exists():
        raise FileNotFoundError(f"CRITICAL: Could not find dataset at {csv_path}")
    if not schema_path.exists():
        raise FileNotFoundError(f"CRITICAL: Could not find schema at {schema_path}")

    required = ["DB_USER", "DB_PASSWORD", "DB_HOST", "DB_PORT", "DB_NAME"]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        raise ValueError(f"Missing .env variables: {', '.join(missing)}")

    db_url = URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        database=os.getenv("DB_NAME"),
    )
    engine = create_engine(db_url, connect_args={"sslmode": "require"})

    print(f"Executing schema setup from:\n  {schema_path}")
    with engine.begin() as conn:
        conn.execute(text(schema_path.read_text(encoding="utf-8")))

    print(f"Loading clinical data from:\n  {csv_path}")
    df = pd.read_csv(csv_path)

    print(f"Ingesting {len(df)} records into remote AWS PostgreSQL instance...")
    df.to_sql(
        "patient_encounters",
        engine,
        if_exists="append",
        index=False,
        method="multi",
        chunksize=500,
    )

    print("Baseline legacy data ingestion complete.")


if __name__ == "__main__":
    ingest_data()
