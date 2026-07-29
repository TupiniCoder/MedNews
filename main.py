import os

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

def _extrair_doi_puro(doi_bruto: str) -> str:
    """
    Limpa URLs e prefixos, retornando apenas o código oficial do DOI.
    Ex: 'https://doi.org/10.1016/j.med' -> '10.1016/j.med'
    """
    if not doi_bruto:
        return ""
    
    # Localiza o início do padrão universal do DOI
    indice = doi_bruto.find("10.")
    
    if indice != -1:
        # Retorna a string do "10." em diante
        return doi_bruto[indice:]
        
    return doi_bruto.strip()

def search_and_store_articles(fontes: str|list, assunto_medico: str) -> None:
    """Função para buscar artigos médicos e armazená-los no banco de dados."""
    sources = fontes
    subject = assunto_medico  # Exemplo de assunto médico

    resultado = ResearcherFactory.search(
        source=sources,
        query=subject,
    )

    for artigo in resultado:  
        artigo['doi'] = _extrair_doi_puro(artigo.get('doi', ''))

        try:
            ArticleFactory().add_article(article_data=artigo)
        except Exception as e:
            print(f"Erro ao adicionar artigo: {e}")
        print("-" * 60)
        print(f"Título: {artigo['title']}")
        print(f"PMCID: {artigo['pmcid']}")
        print(f"DOI: {artigo['doi']}")
        print(f"Data: {artigo['pub_date']}")
        print(f"Link XML: {artigo['url_xml']}")
        print(f"Link PDF: {artigo['link_pdf']}")
        print(f"Abstract: {artigo['abstract'][:150]}...")
        print(f"Journal: {artigo['journal']}")
    


def extract_article_content():
    """Funcao que extrai o conteudo do artigo a partir do PDF ou XML, salvando o conteudo em um arquivo local e atualizando o caminho no banco de dados"""
    factory = ArticleFactory()
    artigos_sem_pdf = factory.get_articles_without_pdf_or_xml()
    extractor_factory = ExtractorFactory()

    pasta_pdf_or_xml = r"C:\Users\danie\MedNews\MedNews\data\pdf_or_xml"
    os.makedirs(pasta_pdf_or_xml, exist_ok=True)
    

    for artigo in artigos_sem_pdf:
        url_xml = artigo.get("url_xml")
        link_pdf = artigo.get("link_pdf")
        pmcid = artigo.get("pmcid")
        source = artigo.get("source")
        caminho_xml = os.path.join(pasta_pdf_or_xml, f"XML_{artigo['doi'].replace('/', '_')}.txt")
        caminho_pdf = os.path.join(pasta_pdf_or_xml, f"PDF_{artigo['doi'].replace('/', '_')}.txt")

        if source == "europe_pmc" and pmcid:
        # Verifica se o artigo é do Europe PMC e possui PMCID, então tenta extrair o XML oficial e salva em um arquivo local
                try:
                    extracted_content = extractor_factory.extract_text(pmcid, method="pmc_xml")
                    if extracted_content:
                        with open(caminho_xml, "w", encoding="utf-8") as f:
                            f.write(extracted_content)
                        factory.update_article_pdf_or_xml(artigo["doi"], caminho_xml)
                    else:
                        print(f"[-] Falha: Conteúdo extraído do XML para o artigo DOI: {artigo['doi']} está vazio.")
                except Exception as e:
                    print(f"Erro ao extrair conteúdo do XML para o artigo DOI: {artigo['doi']}. Erro: {e}")

        elif source == "openalex" and "grobid-xml" in url_xml:
        # Verifica se o artigo é do OpenAlex e possui URL de GROBID XML, então tenta extrair o XML oficial e salva em um arquivo local
                try:
                    extracted_content = extractor_factory.extract_text(url_xml, method="openalex_xml")
                    if extracted_content:
                        with open(caminho_xml, "w", encoding="utf-8") as f:
                            f.write(extracted_content)
                        factory.update_article_pdf_or_xml(artigo["doi"], caminho_xml)
                    else:
                        print(f"[-] Falha: Conteúdo extraído do XML para o artigo DOI: {artigo['doi']} está vazio.")
                except Exception as e:
                    print(f"Erro ao extrair conteúdo do XML para o artigo DOI: {artigo['doi']}. Erro: {e}")
                
        else:
        # Se o artigo não for do Europe PMC ou OpenAlex, tenta baixar o PDF usando o LlamaParse e salva em um arquivo local
            try:
                print(f"Tentando baixar PDF para o artigo DOI: {artigo['doi']} a partir da URL: {link_pdf}")
                extracted_content = extractor_factory.extract_text(link_pdf, method="llama_parse")
                time.sleep(3)  # Pausa de 3 segundos entre os downloads para evitar sobrecarga
                if extracted_content:
                    with open(caminho_pdf , "w" , encoding="utf-8") as f:
                        f.write(extracted_content)
                    factory.update_article_pdf_or_xml(artigo["doi"], caminho_pdf)
                else:
                    print(f"[-] Falha: Conteúdo extraído do PDF para o artigo DOI: {artigo['doi']} está vazio.")
            except Exception as e:
                print(f"Erro ao baixar PDF para o artigo DOI: {artigo['doi']}. Erro: {e}")

def parser_article():
    """"Funcao para parsear o artigo, salvando os fragmentos na tabela dados_instrinsecos"""
    artigos_com_pdf = ArticleFactory().get_articles_with_pdf_or_xml()
    parser = ArticleSlicer()

    for artigos in artigos_com_pdf:
        doi = artigos.get("doi")
        path_pdf = artigos.get("path_pdf")
        is_parsed = artigos.get("is_parsed")

        if is_parsed:
            print(f"[*] Artigo DOI: {doi} já foi parseado. Pulando...")
            continue
        
        if "XML" in path_pdf:
            with open(path_pdf, "r", encoding="utf-8") as f:
                extracted_content = f.read()
        elif "PDF" in path_pdf:
            with open(path_pdf , "r" , encoding="utf-8") as f:
                extracted_content = f.read()

        
        if extracted_content:
            # Conteudo do Artigo Extraido! Realizando parser...
            print(f"[*] Conteúdo extraído com sucesso para o artigo DOI: {doi}. Iniciando o parse...")
            try:
                artigo_parseado= parser.slice_article(extracted_content)
                print(artigo_parseado)
                ArticleFactory().add_article_data(doi, artigo_parseado)
                print(f"[*] Artigo DOI: {doi} parseado e salvo com sucesso.")
            except Exception as e:
                print(f"Erro ao parsear o artigo DOI: {doi}. Erro: {e}")

def summarizer_article():
    """"Funcao para resumir o artigo a partir do conteudo parseado, salvando o resumo na tabela resumos""" 
    summarizer = ArticleSummary()
    articles_parsed = ArticleFactory().get_article_parsed()

    for artigo in articles_parsed:
        doi = artigo.get("doi")
        is_summarized = artigo.get("is_summarized")
        if is_summarized:
            print(f"[*] Artigo DOI: {doi} já possui resumo. Pulando...")
            continue

        try:
            dados_intrinsecos = ArticleFactory().get_article_data(doi)
            resumo_final = summarizer.summarize_article(dados_intrinsecos)
            ArticleFactory().add_resumo_medico(doi, resumo_final)
            print(f"[*] Artigo DOI: {doi} resumido e salvo com sucesso.")
        except Exception as e:
            print(f"Erro ao resumir o artigo DOI: {doi}. Erro: {e}")

search_and_store_articles(fontes="europe_pmc" , assunto_medico="semaglutide")
extract_article_content()
# parser_article()
# summarizer_article()

