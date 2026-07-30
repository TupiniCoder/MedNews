from typing import Optional, List, Dict
from datetime import datetime, date
from sqlalchemy.orm import Session
from data.repository.database import SessionLocal
from data.repository.models import Artigo, DadosEstatisticos, Resumos, Usuarios, StatusArtigo
from dateutil import parser

class ArticleFactory:
    """Active Record simplificado: acessa o banco mas expõe apenas dicionários."""

    def _get_session(self) -> Session:
        return SessionLocal()

    def add_article(self, article_data: Dict) -> str:
        """Salva um novo artigo (ou atualiza se o DOI já existir). Retorna o DOI."""
        with self._get_session() as session:
            existing = session.query(Artigo).filter_by(doi=article_data["doi"]).first()
            if existing:
                # Atualiza campos
                for key, value in article_data.items():
                    if key == "data_publicacao" and isinstance(value, str):
                        value = datetime.strptime(value, "%Y-%m-%d").date()
                    if hasattr(existing, key) and key != "doi":
                        setattr(existing, key, value)
            else:
                artigo = Artigo(
                    doi=article_data["doi"],
                    pmcid=article_data.get("pmcid"),
                    titulo=article_data.get("title"),
                    data_publicacao=self._parse_date(article_data.get("pub_date")),
                    autores=article_data.get("authors"),
                    jornal=article_data.get("journal"),
                    categoria_medica=article_data.get("medical_category"),
                    url_xml=article_data.get("url_xml"),
                    link_pdf=article_data.get("link_pdf"),
                    has_pdf_or_xml=article_data.get("has_pdf_or_xml", False),
                    path_pdf=article_data.get("path_pdf"),
                    data_registro=datetime.utcnow(),
                    is_summarized=article_data.get("is_summarized", False),
                    source=article_data.get("source"),
                )
                session.add(artigo)
            session.commit()
            return article_data["doi"]
        
    def update_article_pdf_or_xml(self, doi: str, path_pdf: Optional[str]) -> None:
        """Atualiza o caminho do PDF de um artigo existente."""
        with self._get_session() as session:
            artigo = session.query(Artigo).filter_by(doi=doi).first()
            if not artigo:
                raise ValueError(f"Artigo com DOI {doi} não encontrado.")
            artigo.path_pdf = path_pdf
            artigo.has_pdf_or_xml = bool(path_pdf)
            session.commit()
            

    def add_article_data(self, doi: str, summary_data: Dict) -> None:
        """Adiciona (ou atualiza) o resumo estruturado e marca o artigo como resumido."""
        with self._get_session() as session:
            artigo = session.query(Artigo).filter_by(doi=doi).first()
            if not artigo:
                raise ValueError(f"Artigo com DOI {doi} não encontrado.")

            resumo = session.query(DadosEstatisticos).filter_by(doi=doi).first()
            if resumo:
                for key, value in summary_data.items():
                    if hasattr(resumo, key):
                        setattr(resumo, key, value)
            else:
                try:
                    resumo = DadosEstatisticos(
                        doi=doi,
                        metadados=summary_data.get("metadados"),
                        populacao=summary_data.get("populacao_pico"),
                        intervencao=summary_data.get("intervencao_pico"),
                        resultados_quantitativos=summary_data.get("resultados_quantitativos"),
                        resultados_qualitativos=summary_data.get("resultados_qualitativos"),
                        desfechos=summary_data.get("desfechos"),
                    )
                    artigo.is_parsed = True  # Marca o artigo como resumido

                except Exception as e:
                    print(f"Erro ao parsear o artigo|  DOI {doi}: {e}")
                    return None
                session.add(resumo)

            session.commit()

    def add_resumo_medico(self, doi:str, resumo_gerado:str):
        """Adiciona o resumo medico gerado pelo summarizer_agent"""
        with self._get_session() as session:
            artigo = session.query(Artigo).filter_by(doi=doi).first()
            if not artigo:
                raise ValueError(f"Artigo com DOI {doi} não encontrado.")
            
            resumo = session.query(Resumos).filter_by(doi=doi).first()
            if resumo:
                if hasattr(resumo, resumo_gerado):
                    print(f"Resumo médico para o artigo DOI {doi} já existe.")
                    return None
            else:
                try:
                    resumo = Resumos(
                        doi=doi,
                        resumo_medico=resumo_gerado
                    )
                    artigo.is_summarized = True  # Marca o artigo como resumido
                except Exception as e:
                    print(f"Erro ao criar o resumo médico para o artigo DOI {doi}: {e}")
                    return None
                

                session.add(resumo)
                    
            session.commit()

    def add_status_artigo(self, doi:str, status:str, alertas:Optional[List[str]]=None, impacto_clinico:Optional[Dict]=None) -> None:
        """Adiciona ou atualiza o status do artigo."""
        with self._get_session() as session:            
            status_artigo = session.query(StatusArtigo).filter_by(doi=doi).first()
            if status_artigo:
                status_artigo.status = status
                status_artigo.alertas = alertas
            else:
                try:
                    status_artigo = StatusArtigo(
                        doi=doi,
                        status=status,
                        alertas=alertas,
                        impacto_clinico=impacto_clinico  # Inicialmente None, pode ser atualizado depois
                    )
                except Exception as e:
                    print(f"Erro ao criar o status do artigo DOI {doi}: {e}")
                    return None
                
                session.add(status_artigo)
                    
            session.commit()

    def get_articles_by_medical_category(self, category: str) -> List[Dict]:
        """Busca artigos por categoria médica (texto exato)."""
        with self._get_session() as session:
            artigos = session.query(Artigo).filter_by(categoria_medica=category).all()
            return [self._artigo_to_dict(a) for a in artigos]

    def get_summarized_articles(self) -> List[Dict]:
        """Retorna todos os artigos que já foram resumidos."""
        with self._get_session() as session:
            artigos = session.query(Artigo).filter_by(is_summarized=True).all()
            return [self._artigo_to_dict(a) for a in artigos]
        
    def get_articles_without_pdf_or_xml(self) -> List[Dict]:
        """Retorna todos os artigos que NAO possuem PDF ou XML disponível."""
        with self._get_session() as session:
            artigos = session.query(Artigo).filter_by(has_pdf_or_xml=False).all()
            return [self._artigo_to_dict(a) for a in artigos]

    def get_articles_with_pdf_or_xml(self) -> List[Dict]:
        """Retorna todos os artigos que possuem PDF ou XML disponível."""
        with self._get_session() as session:
            artigos = session.query(Artigo).filter_by(has_pdf_or_xml=True).all()
            return [self._artigo_to_dict(a) for a in artigos]
        
    def get_article_parsed(self) -> List[Dict]:
        """Retorna todos os artigos que foram parseados e possuem dados estatisticos."""
        with self._get_session() as session:
            artigos = session.query(Artigo).filter_by(is_parsed=True).all()
            return [self._artigo_to_dict(a) for a in artigos]
        
    def get_statistical_data(self, doi: str) -> Optional[Dict]:
        """Recupera os dados estatisticos de um artigo."""
        with self._get_session() as session:
            resumo = session.query(DadosEstatisticos).filter_by(doi=doi).first()
            if not resumo:
                return None
            return {
                "doi": resumo.doi,
                "metadados": resumo.metadados,
                "populacao": resumo.populacao,
                "intervencao": resumo.intervencao,
                "resultados_quantitativos": resumo.resultados_quantitativos,
                "resultados_qualitativos": resumo.resultados_qualitativos,
                "desfechos": resumo.desfechos,
            }
    
    def articles_doi_for_users(self, user_id: str) -> List:
        """Retorna todos os DOIs dos artigos que foram enviados para um usuário específico."""
        with self._get_session() as session:
            usuario = session.query(Usuarios).filter_by(id=user_id).first()
            if not usuario:
                return "Usuário não encontrado."
            artigos = usuario.artigos_recebidos
            return [a.doi for a in artigos]


    def _artigo_to_dict(self, artigo: Artigo) -> Dict:
        return {
            "doi": artigo.doi,
            "pmcid": artigo.pmcid,
            "titulo": artigo.titulo,
            "data_publicacao": artigo.data_publicacao.isoformat() if artigo.data_publicacao else None,
            "autores": artigo.autores,
            "jornal": artigo.jornal,
            "categoria_medica": artigo.categoria_medica,
            "url_xml": artigo.url_xml,
            "link_pdf": artigo.link_pdf,
            "has_pdf_or_xml": artigo.has_pdf_or_xml,
            "path_pdf": artigo.path_pdf,
            "data_registro": artigo.data_registro.isoformat() if artigo.data_registro else None,
            "is_summarized": artigo.is_summarized,
            "source": artigo.source,
        }

    

    @staticmethod
    def _parse_date(value):
        if value is None:
            return None
            
        if isinstance(value, str):
            # Remove espaços extras nas pontas
            value = value.strip()
            # Define 1º de Janeiro do ano atual como padrão para preencher lacunas
            data_padrao = datetime(datetime.now().year, 1, 1)
            try:
                # Converte formatos como "2026", "05/2026", "25/12/2026"
                return parser.parse(value, default=data_padrao, dayfirst=True).date()
            except (ValueError, TypeError):
                return None    
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
            
        return value
