from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker
from backend.app.config import DATABASE_URL

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def ensure_schema_migrations():
    """
    Creates missing tables and safely adds any new Phase 2 columns to existing SQLite tables.
    """
    Base.metadata.create_all(bind=engine)
    inspector = inspect(engine)

    alter_statements = []
    if "portfolios" in inspector.get_table_names():
        existing_cols = {c["name"] for c in inspector.get_columns("portfolios")}
        portfolio_additions = {
            "total_insured_value": "FLOAT DEFAULT 0.0",
            "completeness_score": "FLOAT DEFAULT 0.0",
            "consistency_score": "FLOAT DEFAULT 0.0",
            "provenance_score": "FLOAT DEFAULT 0.0",
            "recency_score": "FLOAT DEFAULT 0.0",
            "overall_quality_score": "FLOAT DEFAULT 0.0",
            "open_issues_count": "INTEGER DEFAULT 0",
        }
        for col, col_type in portfolio_additions.items():
            if col not in existing_cols:
                alter_statements.append(f"ALTER TABLE portfolios ADD COLUMN {col} {col_type}")

    if "properties" in inspector.get_table_names():
        existing_cols = {c["name"] for c in inspector.get_columns("properties")}
        property_additions = {
            "data_quality_score": "FLOAT DEFAULT 0.0",
            "validation_status": "VARCHAR(50) DEFAULT 'unvalidated'",
        }
        for col, col_type in property_additions.items():
            if col not in existing_cols:
                alter_statements.append(f"ALTER TABLE properties ADD COLUMN {col} {col_type}")

    if alter_statements:
        with engine.begin() as conn:
            for stmt in alter_statements:
                conn.execute(text(stmt))

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
