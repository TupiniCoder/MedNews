from api.v1.researcher.factory import ResearcherFactory
from data.repository.factory import ArticleFactory
from api.v1.cleaner.pdf_extractor import ExtractorPMC
from api.v1.cleaner.grobid_api import GrobidExtractor
from api.v1.agents.slicer_agent import ArticleSlicer
from api.v1.agents.summarizer_agent import ArticleSummary
from api.v1.agents.categorizer_agent import Medical_CategorizerAgent
from dotenv import load_dotenv

load_dotenv()

def search_and_store_articles(fontes: str|list, assunto_medico: str) -> None:
    """Função para buscar artigos médicos e armazená-los no banco de dados."""
    sources = fontes
    subject = assunto_medico  # Exemplo de assunto médico

    resultado = ResearcherFactory.search(
        source=sources,
        query=subject,
    )

    for artigo in resultado:

        title = artigo.get("title", "Título não disponível")
        categorizer = Medical_CategorizerAgent()
        specialities = categorizer.categorize_article(title)
        artigo['medical_category'] = specialities
        
        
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
        print(f"Journal: {artigo["journal"]}")


def extractor_pdf_from_url():
    """Função para extrair PDFs de artigos que possuem URL mas não possuem PDF armazenado."""
    factory = ArticleFactory()
    artigos_sem_pdf = factory.get_articles_without_pdf()
    extractor = ExtractorPMC()

    for artigo in artigos_sem_pdf:
        url = artigo.get("url")
        if url:
            try:
                print(f"Tentando baixar PDF para o artigo DOI: {artigo['doi']} a partir da URL: {url}")
                # Aqui você chamaria a função que baixa o PDF e retorna o caminho do arquivo
                path_pdf = extractor.baixar_pdf_europepmc(url)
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

search_and_store_articles(fontes="europe_pmc" , assunto_medico="Semaglutide")
