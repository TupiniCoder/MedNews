from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Em produção, leia de variáveis de ambiente. Exemplo estático:
DATABASE_URL = "sqlite:///mednews.db"  # Caminho para o banco de dados SQLite local

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

