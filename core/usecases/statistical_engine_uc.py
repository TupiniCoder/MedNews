from ..interfaces.interfaces import IArticleRepository
from ..domain.statistical_engine import StatisticalEngine


class StatisticalEngineUseCase:
    def __init__(self, article_repository: IArticleRepository):
        self.article_repository = article_repository
        self.statistical_engine = StatisticalEngine()

    def analyze_article(self, doi: str) -> dict:
        # Recupera os dados do artigo usando o repositório
        article_data = self.article_repository.get_statistical_data(doi)
        if not article_data:
            raise ValueError(f"Artigo com DOI {doi} não encontrado.")
        resultados_estatisticos = article_data.get('resultados_quantitativos')

        analysis_result = self.statistical_engine.analisar(resultados_estatisticos)

        # Atualiza o status do artigo no repositório com os resultados da análise
        try:
            self.article_repository.add_status_artigo(doi, analysis_result['status_validade'], analysis_result['alertas'], analysis_result['impacto_clinico'])
        except Exception as e:
            print(f"Erro ao atualizar o status do artigo DOI {doi}: {e}")

        return analysis_result