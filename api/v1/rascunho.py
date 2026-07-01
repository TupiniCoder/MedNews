import requests
import json

class DOAJAPI:
    BASE_URL = "https://doaj.org/api"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "DOAJ-Script/1.0"
        })

    def search_articles(self, query, page=1, page_size=10):
        """
        Busca artigos no DOAJ.
        
        :param query: Termo de busca (ex: 'computação', 'machine learning')
        :param page: Número da página
        :param page_size: Quantidade de resultados por página (máx 100)
        :return: Dicionário com os resultados da busca
        """
        endpoint = f"{self.BASE_URL}/search/articles/{query}"
        params = {
            "page": page,
            "pageSize": page_size
        }
        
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

if __name__ == "__main__":
    doaj = DOAJAPI()
    
    print("--- Busca de Artigos ---")
    try:
        articles = doaj.search_articles("inteligência artificial", page=1, page_size=5)
        print(json.dumps(articles, indent=2, ensure_ascii=False))
    except requests.exceptions.HTTPError as e:
        print(f"Erro ao buscar artigos: {e}")

    print("\n--- Busca de Periódicos ---")
    try:
        journals = doaj.search_journals("ciência da computação", page=1, page_size=5)
        print(json.dumps(journals, indent=2, ensure_ascii=False))
    except requests.exceptions.HTTPError as e:
        print(f"Erro ao buscar periódicos: {e}")
