from api.v1.researcher.factory import ResearcherFactory
from data.repository.factory import ArticleFactory
from api.v1.cleaner.factory import ExtractorFactory
from api.v1.agents.slicer_agent import ArticleSlicer
from api.v1.agents.summarizer_agent import ArticleSummary
from api.v1.agents.categorizer_agent import Medical_CategorizerAgent
from dotenv import load_dotenv
import json
import time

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
        print(f"PMCID: {artigo['pmcid']}")
        print(f"DOI: {artigo['doi']}")
        print(f"Data: {artigo['pub_date']}")
        print(f"Link: {artigo['url']}")
        print(f"Abstract: {artigo['abstract'][:150]}...")
        print(f"Journal: {artigo['journal']}")


def extractor_pdf_from_url():
    """Função para extrair PDFs de artigos que possuem URL mas não possuem PDF armazenado."""
    factory = ArticleFactory()
    artigos_sem_pdf = factory.get_articles_without_pdf_or_xml()
    extractor_factory = ExtractorFactory()

    for artigo in artigos_sem_pdf:
        url = artigo.get("url")
        pmcid = artigo.get("pmcid")
        source = artigo.get("source")

        if source == "europe_pmc" and pmcid:
            # Quando for europe_pmc, nao havera a extracao de pdf, apenas de XML do artigo.
            print(f"[*] Artigo DOI: {artigo['doi']} é do Europe PMC. Pulando download de PDF, pois será extraído o XML oficial.")
            if url:
                factory.update_article_pdf_or_xml(artigo["doi"], "XML")
            continue

        if url:
            try:
                print(f"Tentando baixar PDF para o artigo DOI: {artigo['doi']} a partir da URL: {url}")
                path_pdf = extractor_factory.download_pdf(url)
                time.sleep(3)  # Pausa de 3 segundos entre os downloads para evitar sobrecarga
                factory.update_article_pdf_or_xml(artigo["doi"], path_pdf)

            except Exception as e:
                print(f"Erro ao baixar PDF para o artigo DOI: {artigo['doi']}. Erro: {e}")
        else:
            print(f"Artigo DOI: {artigo['doi']} não possui URL para download do PDF.")


def cleaner_and_summarizer():
    """Função para limpar e resumir artigos que possuem PDF armazenado."""
    artigos_com_pdf = ArticleFactory().get_articles_with_pdf_or_xml()
    extractor_factory = ExtractorFactory()
    slicer = ArticleSlicer()
    summarizer = ArticleSummary()

    for artigo in artigos_com_pdf:
        print(f"[*] Processando artigo DOI: {artigo['doi']}...")
        if artigo.get('is_summarized') == True:
            #Pula caso o artigo ja tenha sido resumido.
            continue
        path_pdf = artigo.get("path_pdf")
        source = artigo.get("source")
        pmcid = artigo.get("pmcid")
    
        if path_pdf:
            print(f"[*] Extraindo conteúdo do PDF para o artigo DOI: {artigo['doi']}...")
            try:
                if source == "europe_pmc" and pmcid:
                    extracted_content = extractor_factory.extract_text(pmcid, method="pmc_xml")
                else:
                    extracted_content = extractor_factory.extract_text(path_pdf, method="llama_parse")
                
                if extracted_content:
                    # Resumir o conteúdo extraído
                    print("[*] Enviando artigo para o Agente LLM...")
                    artigo_estruturado = slicer.slice_article(extracted_content)
                    print(artigo_estruturado)
                    ArticleFactory().add_summary(artigo["doi"], artigo_estruturado)
                    resumo_final = summarizer.summarize_article(artigo_estruturado)
                    ArticleFactory().add_resumo_medico(artigo['doi'], resumo_final)
                    
                    print(f"Artigo DOI: {artigo['doi']} processado com sucesso.")
                else:
                    print(f"Falha ao extrair conteúdo do PDF para o artigo DOI: {artigo['doi']}.")
            except Exception as e:
                print(f"Erro ao processar artigo DOI: {artigo['doi']}. Erro: {e}")
        else:
            print(f"Artigo DOI: {artigo['doi']} não possui caminho de PDF válido.")

search_and_store_articles(fontes="openalex" , assunto_medico="Thyroid Cancer")
extractor_pdf_from_url()
cleaner_and_summarizer()
