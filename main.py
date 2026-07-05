# if __name__ == "__main__":
#     doaj = ReseachDOAJ()

#     assunto_medico = "Cancer"  # Exemplo de assunto médico
#     print("Buscando artigos médicos com licença comercial dos últimos 3 anos...\n")
#     try:
#         result = doaj.search_medical_commercial_last_3_years(subject=assunto_medico, page=1, page_size=10)
#         articles = result.get("results", [])
        
#         if not articles:
#             print("Nenhum artigo encontrado.")
#         else:
#             for art in articles:
#                 parsed = doaj.parse_article(art)
#                 print("-" * 60)
#                 print(f"Título: {parsed['title']}")
#                 print(f"Data: {parsed['pub_date']}")
#                 print(f"Link: {parsed['url']}")
#                 print(f"Abstract: {parsed['abstract'][:150]}...")
#             print("-" * 60)
#             print(f"\nTotal de artigos indexados para essa query: {result.get('total')}")
            
#     except requests.exceptions.HTTPError as e:
#         print(f"Erro na requisição: {e}")

from api.v1.researcher.factory import ResearcherFactory
from data.repository.factory import ArticleFactory



def search_and_store_articles(fontes: str|list, assunto_medico: str) -> None:
    """Função para buscar artigos médicos e armazená-los no banco de dados."""
    sources = fontes #str ou lista de fontes, ex: ['doaj', 'openalex']
    subject = assunto_medico  # Exemplo de assunto médico

    resultado = ResearcherFactory.search(
        source=sources,
        query=subject,
    )

    for artigo in resultado:
        try:
            ArticleFactory.add_article(artigo)
        except Exception as e:
            print(f"Erro ao adicionar artigo: {e}")
        print("-" * 60)
        print(f"Título: {artigo['title']}")
        print(f"DOI: {artigo['doi']}")
        print(f"Data: {artigo['pub_date']}")
        print(f"Link: {artigo['url']}")
        print(f"Abstract: {artigo['abstract'][:150]}...")


