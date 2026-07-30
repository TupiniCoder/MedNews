from abc import ABC, abstractmethod
from typing import List, Dict, Optional


class IArticleRepository(ABC):

    @abstractmethod
    def get_statistical_data(self, doi: str) -> Optional[Dict]:
        """Recupera os dados estatisticos de um artigo."""
        pass

    @abstractmethod
    def add_status_artigo(self, doi: str, status: str, alertas: Optional[List[str]] = None, impacto_clinico: Optional[Dict] = None) -> None:
        """Adiciona ou atualiza o status de um artigo."""
        pass