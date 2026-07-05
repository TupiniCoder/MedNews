from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from api.v1.researcher.doaj import ReseachDOAJ
from api.v1.researcher.openalex import ResearchOpenAlex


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
        return {
            "title": article.get("title", "N/A"),
            "authors": self._extract_authors(article),
            "pub_date": article.get("publication_date", "N/A"),
            "journal": article.get("journal", {}).get("name", "N/A") if isinstance(article.get("journal"), dict) else "N/A",
            "abstract": article.get("abstract", "N/A"),
            "url": article.get("doi", "N/A"),   # ou article.get("pdf_url", "N/A")
            "source": "openalex",
            "doi": article.get("doi", "N/A"),
        }

    @staticmethod
    def _extract_authors(article: dict) -> str:
        authors = article.get("authors", [])
        if not authors:
            return "N/A"
        return ", ".join(
            a.get("name", "N/A") for a in authors if isinstance(a, dict)
        )


# Registro das implementações conhecidas (ponto de extensão: basta adicionar mais linhas)
ResearcherFactory.register("doaj", DOAJResearcher)
ResearcherFactory.register("openalex", OpenAlexResearcher)
