from sqlalchemy import Column, String, Date, Boolean, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base

class Artigo(Base):
    __tablename__ = "artigos"

    doi = Column(String(255), primary_key=True, index=True)
    titulo = Column(String(500), nullable=False)
    data_publicacao = Column(Date, nullable=True)
    autores = Column(Text, nullable=True)            # Pode armazenar JSON ou lista como string
    jornal = Column(String(255), nullable=True)
    categoria_medica = Column(String(255), nullable=True)
    path_pdf = Column(String(500), nullable=True)
    data_registro = Column(DateTime, default=datetime.utcnow)
    is_summarized = Column(Boolean, default=False)

    resumo = relationship("Resumo", back_populates="artigo", uselist=False, cascade="all, delete-orphan")


class Resumo(Base):
    __tablename__ = "resumos"

    doi = Column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"), primary_key=True)
    metadados = Column(Text, nullable=True)          # JSON string
    populacao = Column(Text, nullable=True)
    intervencao = Column(Text, nullable=True)
    resultados = Column(Text, nullable=True)
    impacto_clinico = Column(Text, nullable=True)
    resumo_medico = Column(Text, nullable=True)

    artigo = relationship("Artigo", back_populates="resumo")
