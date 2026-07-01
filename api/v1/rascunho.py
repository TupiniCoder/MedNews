import requests
import json
from datetime import datetime
import urllib.parse

class DOAJAPI:
    BASE_URL = "https://doaj.org/api/v2"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "DOAJ-Script/1.0"
        })

    def search_articles(self, query, page=1, page_size=10, filter_str=None, sort_str=None):
        """
        Busca artigos no DOAJ combinando a query e os filtros (Lucene/Elasticsearch).
        """

        if filter_str:
            full_query = f"({query}) AND {filter_str}"
        else:
            full_query = query
            
        # 2. Como a query vai no PATH da URL, ela precisa ser codificada (URL Encode)
        # Isso transforma espaços em %20, aspas em %22, evitando quebra do link
        encoded_query = urllib.parse.quote(full_query)
        
        endpoint = f"{self.BASE_URL}/search/articles/{encoded_query}"
        
        # 3. O parâmetro 'sort' é nativamente suportado pela API como query param
        params = {
            "page": page,
            "pageSize": page_size
        }
        if sort_str:
            params["sort"] = sort_str

        response = self.session.get(endpoint, params=params)
        response.raise_for_status()
        return response.json()
    
    def search_journals(self, query, page=1, page_size=10):
        """
        Busca periódicos no DOAJ.
        
        :param query: Termo de busca
        :param page: Número da página
        :param page_size: Quantidade de resultados por página (máx 100)
        :return: Dicionário com os resultados da busca
        """
        endpoint = f"{self.BASE_URL}/search/journals/{query}"
        params = {
            "page": page,
            "pageSize": page_size
        }
        
        response = self.session.get(endpoint, params=params)
        response.raise_for_status()
        return response.json()

    def get_journal_by_issn(self, issn):
        """
        Obtém informações de um periódico específico pelo ISSN.
        
        :param issn: ISSN do periódico
        :return: Dicionário com as informações do periódico
        """
        endpoint = f"{self.BASE_URL}/journals/{issn}"
        response = self.session.get(endpoint)
        response.raise_for_status()
        return response.json()

    def search_medical_commercial_last_3_years(self, page=1, page_size=10):
        """
        Retorna artigos médicos de licença comercial publicados nos últimos 3 anos.
        """
        current_year = datetime.now().year
        start_year = current_year - 3
        
        # 1. Filtro de ano: o DOAJ aceita o atalho 'year' diretamente
        year_filter = f"year:[{start_year} TO {current_year}]"

        # 2. Filtro de licença: usar o formato indexado (hifenizado e sem aspas)
        license_filter = "license:CC-BY OR license:CC-BY-SA OR license:CC0"

        # 3. Junta os filtros com a sintaxe Booleana do Lucene
        full_filter = f"({year_filter}) AND ({license_filter})"

        # 4. Sort seguro: 'created_date' é o campo oficial de data de indexação e nunca falha
        sort = "created_date:desc" 

        # O termo principal de busca
        query = "medicine"
        
        return self.search_articles(
            query=query,
            page=page,
            page_size=page_size,
            filter_str=full_filter,
            sort_str=sort
        )

def display_article(article):
    bibjson = article.get("bibjson", {})
    title = bibjson.get("title", "N/A")
    abstract = bibjson.get("abstract", "N/A")
    authors_list = bibjson.get("author", [])
    authors = ", ".join(a.get("name", "N/A") for a in authors_list) if authors_list else "N/A"

    # Data de publicação
    year = bibjson.get("year", "")
    month = bibjson.get("month", "")
    if year and month:
        pub_date = f"{year}-{month:02d}"
    elif year:
        pub_date = str(year)
    else:
        pub_date = "N/A"

    journal_info = bibjson.get("journal", {})
    journal_title = journal_info.get("title", "N/A") if isinstance(journal_info, dict) else "N/A"

    # Link para PDF: procura em bibjson.link[] o objeto com type "fulltext" ou "pdf"
    pdf_url = "N/A"
    links = bibjson.get("link", [])
    for link in links:
        if isinstance(link, dict):
            content_type = link.get("type", "").lower()
            if content_type in ("fulltext", "pdf"):
                pdf_url = link.get("url", "N/A")
                break

    print("-" * 60)
    print(f"Título: {title}")
    print(f"Autores: {authors}")
    print(f"Data de Publicação: {pub_date}")
    print(f"Periódico: {journal_title}")
    print(f"Abstract: {abstract}")
    print(f"PDF: {pdf_url}")
    print("-" * 60)

if __name__ == "__main__":
    doaj = DOAJAPI()
    print("Buscando artigos médicos com licença comercial dos últimos 3 anos...\n")
    try:
        result = doaj.search_medical_commercial_last_3_years(page=1, page_size=10)
        articles = result.get("results", [])
        if not articles:
            print("Nenhum artigo encontrado com os critérios especificados.")
        else:
            for article in articles:
                display_article(article)
    except requests.exceptions.HTTPError as e:
        print(f"Erro na requisição: {e}")
