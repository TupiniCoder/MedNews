from core.interfaces.interfaces import IArticleRepository
from data.repository.factory import ArticleFactory
from typing import Optional, Dict

class RepositoryAdapter(IArticleRepository):
    def __init__(self):
        self.article_factory = ArticleFactory()

    def get_statistical_data(self, doi: str) -> Optional[Dict]:
        """Recupera os dados estatisticos de um artigo."""
        return self.article_factory.get_statistical_data(doi)

    def add_status_artigo(self, doi: str, status: str, alertas: Optional[list[str]] = None, impacto_clinico: Optional[Dict] = None) -> None:
        """Adiciona ou atualiza o status de um artigo."""
        self.article_factory.add_status_artigo(doi, status, alertas, impacto_clinico)