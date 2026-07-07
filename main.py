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
from api.v1.cleaner.pdf_extractor import WebPDFExtractor
from api.v1.cleaner.grobid_api import GrobidExtractor
from api.v1.agents.slicer_agent import ArticleSlicer
from api.v1.agents.summarizer_agent import ArticleSummary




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

            ArticleFactory().add_article(article_data=artigo)
        except Exception as e:
            print(f"Erro ao adicionar artigo: {e}")
        print("-" * 60)
        print(f"Título: {artigo['title']}")
        print(f"DOI: {artigo['doi']}")
        print(f"Data: {artigo['pub_date']}")
        print(f"Link: {artigo['url']}")
        print(f"Abstract: {artigo['abstract'][:150]}...")


def extractor_pdf_from_url():
    """Função para extrair PDFs de artigos que possuem URL mas não possuem PDF armazenado."""
    factory = ArticleFactory()
    artigos_sem_pdf = factory.get_articles_without_pdf()
    extractor = WebPDFExtractor()

    for artigo in artigos_sem_pdf:
        url = artigo.get("url")
        if url:
            try:
                print(f"Tentando baixar PDF para o artigo DOI: {artigo['doi']} a partir da URL: {url}")
                # Aqui você chamaria a função que baixa o PDF e retorna o caminho do arquivo
                path_pdf = extractor.extract_from_url(url)
                factory.update_article_pdf(artigo["doi"], path_pdf)

            except Exception as e:
                print(f"Erro ao baixar PDF para o artigo DOI: {artigo['doi']}. Erro: {e}")
        else:
            print(f"Artigo DOI: {artigo['doi']} não possui URL para download do PDF.")

def cleaner_and_summarizer():
    """Função para limpar e resumir artigos que possuem PDF armazenado."""
    artigos_com_pdf = ArticleFactory.get_articles_with_pdf()
    grobid_extractor = GrobidExtractor()
    slicer = ArticleSlicer()
    summarizer = ArticleSummary()

    for artigo in artigos_com_pdf:
        pdf_path = artigo.get("pdf_path")
        if pdf_path:
            try:
                # Extrair texto do PDF usando GROBID
                extracted_content = grobid_extractor.extract_text_from_pdf(pdf_path)
                if extracted_content:
                    # Resumir o conteúdo extraído
                    artigo_estruturado = slicer.slice_article(extracted_content)
                    resumo_final = summarizer.summarize_article(artigo_estruturado)
                    ArticleFactory.update_article_summary(artigo["doi"], resumo_final)

                    print(f"Artigo DOI: {artigo['doi']} processado com sucesso.")
                else:
                    print(f"Falha ao extrair conteúdo do PDF para o artigo DOI: {artigo['doi']}.")
            except Exception as e:
                print(f"Erro ao processar artigo DOI: {artigo['doi']}. Erro: {e}")
        else:
            print(f"Artigo DOI: {artigo['doi']} não possui caminho de PDF válido.")

search_and_store_articles(fontes="semantic_scholar", assunto_medico="Thyroid Cancer")