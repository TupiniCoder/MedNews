from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# Em produção, leia de variáveis de ambiente. Exemplo estático:
DATABASE_URL = "mysql+pymysql://user:password@localhost:3306/medical_db"

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()
