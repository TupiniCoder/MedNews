import urllib.parse
from datetime import datetime
import requests


class ReseachDOAJ():
    BASE_URL = "https://doaj.org/api/v2"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "DOAJ-Script/1.0"
        })

    def search_articles(self, query, page=1, page_size=10, sort_str=None):
        """
        Busca artigos no DOAJ combinando a query validada (Lucene/Elasticsearch).
        """
        # O urllib.parse.quote é essencial para transformar os espaços e aspas da nossa string
        # complexa em caracteres seguros para URL (ex: %20, %22)
        encoded_query = urllib.parse.quote(query)
        
        endpoint = f"{self.BASE_URL}/search/articles/{encoded_query}"
        
        params = {
            "page": page,
            "pageSize": page_size
        }
        
        # O DOAJ só aceita ordernar por alguns campos raiz nativos, como created_date
        if sort_str:
            params["sort"] = sort_str

        response = self.session.get(endpoint, params=params)
        response.raise_for_status()
        return response.json()

    def search_medical_commercial_last_3_years(self, subject, page=1, page_size=10):
        """
        Retorna artigos médicos de licença comercial publicados nos últimos 3 anos.
        """
        current_year = datetime.now().year
        start_year = current_year - 3
        
        # 1. Filtro de ano: usando a chave exata mapeada no DOAJ
        year_filter = f"bibjson.year:[{start_year} TO {current_year}]"


        # 3. Termo principal
        term = f'"{subject}"'
        
        # 4. Concatenação segura da Query
        full_query = f"({term}) AND ({year_filter})"
        
        # 5. Sort seguro (ordenando pelos recém-adicionados no banco)
        sort = "created_date:desc" 

        return self.search_articles(
            query=full_query,
            page=page,
            page_size=page_size,
            sort_str=sort
        )
    
    @staticmethod
    def parse_article(article):
        bibjson = article.get("bibjson", {})
        
        # Extração segura da data (evitando o bug de mês em string)
        year = bibjson.get("year", "")
        month = bibjson.get("month", "")
        if year and month:
            try:
                pub_date = f"{year}-{int(month):02d}"
            except ValueError:
                pub_date = f"{year}-{month}"
        else:
            pub_date = str(year) if year else "N/A"

        # Extração de Link (procurando PDF ou Fulltext)
        pdf_url = next(
            (link.get("url") for link in bibjson.get("link", []) 
            if isinstance(link, dict) and link.get("type", "").lower() in ("fulltext", "pdf")), 
            "N/A"
        )

        return {
            "title": bibjson.get("title", "N/A"),
            "authors": ", ".join(a.get("name", "N/A") for a in bibjson.get("author", [])),
            "pub_date": pub_date,
            "journal": bibjson.get("journal", {}).get("title", "N/A"),
            "abstract": bibjson.get("abstract", "N/A"),
            "url": pdf_url
        }


# if __name__ == "__main__":
#     doaj = DOAJAPI()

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
