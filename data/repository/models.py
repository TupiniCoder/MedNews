
from sqlalchemy import Column, String, Date, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from data.repository.database import Base, engine

class Artigo(Base):
    __tablename__ = "artigos"

    doi = Column(String(255), primary_key=True, index=True)
    pmcid = Column(String(255), nullable=True, index=True)
    titulo = Column(String(500), nullable=False)
    data_publicacao = Column(Date, nullable=True)
    autores = Column(Text, nullable=True)           
    jornal = Column(String(255), nullable=True)
    categoria_medica: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    has_pdf_or_xml = Column(Boolean, default=False)
    url = Column(String(500), nullable=True)
    path_pdf = Column(String(500), nullable=True)
    data_registro = Column(DateTime, default=datetime.utcnow)
    is_summarized = Column(Boolean, default=False)
    source = Column(String(50), nullable=True)  # Fonte do artigo (ex: "doaj", "pubmed", etc.)

    resumo = relationship("Resumo", back_populates="artigo", uselist=False, cascade="all, delete-orphan")


class Resumo(Base):
    __tablename__ = "resumos"

    doi = Column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"), primary_key=True)
    metadados = Column(JSON, nullable=True)          # JSON string
    populacao = Column(JSON, nullable=True)          # JSON string
    intervencao = Column(JSON, nullable=True)         # JSON string
    resultados = Column(JSON, nullable=True)          # JSON string
    impacto_clinico = Column(JSON, nullable=True)      # JSON string    
    resumo_medico = Column(Text, nullable=True)

    artigo = relationship("Artigo", back_populates="resumo")

Base.metadata.create_all(bind=engine)

