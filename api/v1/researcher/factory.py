from abc import ABC, abstractmethod
import re
from typing import List, Dict, Optional
from api.v1.researcher.doaj import ReseachDOAJ
from api.v1.researcher.openalex import ResearchOpenAlex
from api.v1.researcher.semantic_scholar import SemanticScholarAPI
from api.v1.researcher.europe_pmc import EuropePMC


class BaseResearcher(ABC):
    """Interface única que toda API de busca deve implementar."""

    @abstractmethod
    def search(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:
        """
        Busca artigos e retorna uma lista de dicionários padronizados.
        Cada dicionário contém obrigatoriamente as chaves:
            - title
            - authors
            - doi
            - pub_date
            - journal
            - abstract
            - url
            - source  (identificador da API de origem: 'doaj', 'openalex', etc.)
        """
        ...


class ResearcherFactory:
    """Factory Method + Registry: aberta para extensão, fechada para modificação."""
    _researchers: Dict[str, type] = {}

    @classmethod
    def register(cls, name: str, researcher_cls: type):
        """Registra uma nova classe pesquisadora. Ponto de extensão (OCP)."""
        if not issubclass(researcher_cls, BaseResearcher):
            raise TypeError(f"{researcher_cls} deve herdar de BaseResearcher")
        cls._researchers[name] = researcher_cls

    @classmethod
    def create(cls, name: str, **kwargs) -> BaseResearcher:
        """Instancia o pesquisador registrado sob `name`."""
        researcher_cls = cls._researchers.get(name)
        if researcher_cls is None:
            raise ValueError(f"Pesquisador '{name}' não registrado. Disponíveis: {list(cls._researchers.keys())}")
        return researcher_cls(**kwargs)

    @classmethod
    def search(cls, source: str, query: str, page: int = 1, page_size: int = 10, **kwargs) -> List[Dict[str, str]]:
        """Atalho: cria o pesquisador e executa a busca em uma só chamada."""
        researcher = cls.create(source, **kwargs)
        return researcher.search(query, page=page, page_size=page_size)


# ── Adapter DOAJ ──────────────────────────────────────────────
class DOAJResearcher(BaseResearcher):
    def __init__(self):
        self._api = ReseachDOAJ()

    def search(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:
        raw = self._api.search_medical_commercial_last_3_years(
            subject=query, page=page, page_size=page_size
        )
        results = []
        for article in raw.get("results", []):
            parsed = ReseachDOAJ.parse_article(article)  
            parsed["source"] = "doaj"
            results.append(parsed)
        return results


# ── Adapter SemanticScholar ──────────────────────────────────────────────
class SemanticScholarResearcher(BaseResearcher):
    def __init__(self):
        self._api = SemanticScholarAPI()

    def search(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:
        articles = self._api.buscar_por_assunto(query, limite=page_size)
        results = []
        for article in articles:
            parsed = self._normalize(article)
            parsed["source"] = "semantic_scholar"
            results.append(parsed)
        return results

    def _normalize(self, article: dict) -> Dict[str, str]:
        external_ids = article.get("externalIds") or {}
        doi = external_ids.get("DOI", "N/A")
        doi_url = f"https://doi.org/{doi}" if doi != "N/A" else article.get("url", "N/A")
        oa_pdf = article.get("openAccessPdf") or {}
        url_final = oa_pdf.get("url", doi_url)

        return {
            "title": article.get("title") or "N/A",
            "authors": self._extract_authors(article),
            # Prioriza a data completa, faz fallback pro ano apenas
            "pub_date": article.get("publicationDate") or str(article.get("year", "N/A")),
            # No Semantic Scholar, o jornal vem no campo "venue"
            "journal": article.get("venue") or "N/A",
            "abstract": article.get("abstract") or "N/A",
            "url": url_final, 
            "source": "semanticscholar",
            "doi": doi
        }

    @staticmethod
    def _extract_authors(article: dict) -> str:
        authors = article.get("authors", [])
        if not authors:
            return "N/A"
        return ", ".join(
            a.get("name", "N/A") for a in authors if isinstance(a, dict) and "name" in a
        )

# ── Adapter OpenAlex ──────────────────────────────────────────
class OpenAlexResearcher(BaseResearcher):
    def __init__(self):
        pass  # a chave de API já é lida de env pela classe ResearchOpenAlex

    def search(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:
        api = ResearchOpenAlex(subject=query)
        articles = api.openalex_articles(
            per_page=page_size,
            download_content=False,   # apenas metadados; sem download de PDF
        )
        # Converte a saída do OpenAlex para o formato padronizado
        standardized = []
        for art in articles:
            standardized.append(self._normalize(art))
        return standardized

    def _normalize(self, article: dict) -> Dict[str, str]:
        """Traduz um registro do OpenAlex para o dicionário canônico."""
        # Extrai nome do periódico da estrutura correta
        primary = article.get("primary_location") or {}
        source = primary.get("source") or {}
        journal = source.get("display_name", "N/A")

        return {
            "title": article.get("title", "N/A"),
            "authors": self._extract_authors(article),
            "pub_date": article.get("publication_date", "N/A"),
            "journal": journal,
            "abstract": article.get("abstract", "N/A"),
            "url": self._extract_url(article),
            "source": "openalex",
            "doi": article.get("doi", "N/A"),
        }
    
    def _extract_url(self, article: dict) -> str:
        """Extrai URL relevante do trabalho: PDF > landing page > DOI."""
        # Tenta PDF na localização primária
        primary = article.get("primary_location") or {}
        pdf = primary.get("pdf_url")
        if pdf:
            return pdf

        # Tenta PDF na melhor localização aberta
        best_oa = article.get("best_oa_location") or {}
        pdf = best_oa.get("pdf_url")
        if pdf:
            return pdf

        # Fallback: landing page da localização primária
        landing = primary.get("landing_page_url")
        if landing:
            return landing

        # Último recurso: monta link do DOI
        doi = article.get("doi", "")
        if doi and doi != "N/A":
            return f"https://doi.org/{doi}"

        return "N/A"


    @staticmethod
    def _extract_authors(article: dict) -> str:
        authors = article.get("authors", [])
        if not authors:
            return "N/A"
        return ", ".join(
            a.get("name", "N/A") for a in authors if isinstance(a, dict)
        )

# ── Adapter Europe PMC ─────────────────────────────────────────
class EuropePMCResearcher(BaseResearcher):
    def __init__(self):
        self._api = EuropePMC()

    def search(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:
        articles = self._api.search_articles(query=query, page=page, page_size=page_size)
        results = []
        for article in articles:
            parsed = self._normalize(article)
            parsed["source"] = "europe_pmc"
            results.append(parsed)
        return results

    def _normalize(self, article: dict) -> Dict[str, str]:
        """Traduz um registro do Europe PMC para o dicionário canônico."""
        
        doi = article.get("doi", "N/A")
        url_final = f"https://doi.org/{doi}" if doi != "N/A" else "N/A"
        # O Europe PMC envia uma lista de URLs. Vamos caçar especificamente o PDF aberto.
        lista_urls = article.get("fullTextUrlList", {}).get("fullTextUrl", [])
        for link in lista_urls:
            # Pegamos o link que é explicitamente o PDF hospedado no próprio Europe PMC
            if link.get("documentStyle") == "pdf" and "europepmc.org" in link.get("url", ""):
                url_final = link.get("url")
                break
        # 2. Limpeza de Abstract (O Europe PMC às vezes manda tags HTML)
        abstract_sujo = article.get("abstractText", "N/A")
        abstract_limpo = re.sub(r'<[^>]+>', '', abstract_sujo) if abstract_sujo != "N/A" else "N/A"
        
        journal_info = article.get("journalInfo", {})
        journal_obj = journal_info.get("journal", {})
        journal_name = journal_obj.get("title")

        if not journal_name:
            book_details = article.get("bookOrReportDetails", {})
            journal_name = book_details.get("publisher", "N/A")
        

        return {
            "title": article.get("title", "N/A"),
            # O EuropePMC já entrega a string de autores pronta, separada por vírgula
            "authors": article.get("authorString", "N/A"),
            "pub_date": article.get("firstPublicationDate", str(article.get("pubYear", "N/A"))),
            "journal": journal_name,
            "abstract": abstract_limpo,
            "url": url_final, 
            "source": "europepmc",
            "doi": doi
        }
    
# Registro das implementações conhecidas (ponto de extensão: basta adicionar mais linhas)
ResearcherFactory.register("doaj", DOAJResearcher)
ResearcherFactory.register("openalex", OpenAlexResearcher)
ResearcherFactory.register("semantic_scholar", SemanticScholarResearcher)
ResearcherFactory.register("europe_pmc", EuropePMCResearcher)
