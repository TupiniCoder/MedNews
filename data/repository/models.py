
from typing import List

from sqlalchemy import Column, String, Date, Boolean, DateTime, Text, ForeignKey, PrimaryKeyConstraint ,JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from data.repository.database import Base, engine


class RegistroUsuarioArtigo(Base):
    __tablename__ = "registro_usuario_artigo"
    
    usuario_id: Mapped[str] = mapped_column(String(255), ForeignKey("usuarios.id", ondelete="CASCADE"))
    artigo_doi: Mapped[str] = mapped_column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"))
    data_recebimento: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    __table_args__ = (
        PrimaryKeyConstraint("usuario_id", "artigo_doi"),
    )


class Artigo(Base):
    __tablename__ = "artigos"

    doi = Column(String(255), primary_key=True, index=True)
    pmcid = Column(String(255), nullable=True, index=True)
    titulo = Column(String(500), nullable=False)
    data_publicacao = Column(Date, nullable=True)
    categoria_medica: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    autores = Column(Text, nullable=True)           
    jornal = Column(String(255), nullable=True)
    has_pdf_or_xml = Column(Boolean, default=False)
    url_xml = Column(String(500), nullable=True)
    link_pdf = Column(String(500), nullable=True)
    path_pdf = Column(String(500), nullable=True)
    data_registro = Column(DateTime, default=datetime.utcnow)
    is_summarized = Column(Boolean, default=False)
    is_parsed = Column(Boolean, default=False)
    source = Column(String(50), nullable=True)  # Fonte do artigo (ex: "doaj", "pubmed", etc.)
    usuarios_que_receberam: Mapped[List["Usuarios"]] = relationship(
        "Usuarios",
        secondary="registro_usuario_artigo",
        back_populates="artigos_recebidos"
    )

    dados_estatisticos = relationship("DadosEstatisticos", back_populates="artigo", uselist=False, cascade="all, delete-orphan")
    resumos = relationship("Resumos", back_populates="artigo", uselist=True, cascade="all, delete-orphan")
    status_artigos = relationship("StatusArtigo", back_populates="artigo", uselist=True, cascade="all, delete-orphan")


class DadosEstatisticos(Base):
    __tablename__ = "dados_estatisticos"

    doi = Column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"), primary_key=True)
    metadados = Column(JSON, nullable=True)          # JSON string
    populacao = Column(JSON, nullable=True)          # JSON string
    intervencao = Column(JSON, nullable=True)         # JSON string
    resultados_quantitativos = Column(JSON, nullable=True)          # JSON string
    resultados_qualitativos = Column(JSON, nullable=True)          # JSON string
    desfechos = Column(JSON, nullable=True)      # JSON string 

    artigo = relationship("Artigo", back_populates="dados_estatisticos")

class Resumos(Base):
    __tablename__ = "resumos"

    doi = Column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"), primary_key=True)
    resumo_medico = Column(Text, nullable=True)

    artigo = relationship("Artigo", back_populates="resumos")

class StatusArtigo(Base):
    __tablename__ = "status_artigos"
    doi = Column(String(255), ForeignKey("artigos.doi", ondelete="CASCADE"), primary_key=True)
    status = Column(String(50), nullable=False)
    alertas = Column(JSON, nullable=True)  # JSON string
    impacto_clinico = Column(JSON, nullable=True)  # JSON string

    artigo = relationship("Artigo", back_populates="status_artigos")

class Usuarios(Base):
    __tablename__ = "usuarios"
    id = Column(String(255), primary_key=True, index=True)
    nome = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    especialidade = Column(String(255), nullable=True)
    data_criacao = Column(DateTime, default=datetime.utcnow)
    artigos_recebidos: Mapped[List["Artigo"]] = relationship(
        "Artigo",
        secondary="registro_usuario_artigo",
        back_populates="usuarios_que_receberam"
    )

    


Base.metadata.create_all(bind=engine)

