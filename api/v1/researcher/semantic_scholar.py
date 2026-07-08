import os
from dotenv import load_dotenv
import requests
    
load_dotenv()
class SemanticScholarAPI:
    def __init__(self):
        self.headers = {}
        self.api_key = os.getenv("SCHOLAR_API_KEY")
        self.headers["x-api-key"] = self.api_key

    def buscar_por_assunto(self, assunto: str, limite: int = 10) -> list:
        """
        Busca uma lista de artigos baseada em um tema clínico.
        Retorna apenas os dados essenciais e o link do PDF (se houver).
        """
        url = "https://api.semanticscholar.org/graph/v1/paper/search"
        
        params = {
            "query": assunto,
            "limit": limite,
            "fieldsOfStudy": "Medicine", # Filtro estrito para literatura médica
            "publicationTypes": "ClinicalTrial,MetaAnalysis,Review",
            "fields": "title,authors,year,publicationDate,venue,abstract,isOpenAccess,openAccessPdf,externalIds,url"
        }
        
        print(f"[*] Varrendo Semantic Scholar pelo assunto: '{assunto}'")
        try:
            resposta = requests.get(url, headers=self.headers, params=params, timeout=15)
            
            if resposta.status_code == 200:
                dados = resposta.json()
                total_encontrado = dados.get("total", 0)
                artigos = dados.get("data", [])
                
                print(f"[+] Busca concluída! {total_encontrado} artigos existem sobre o tema. Trazendo os top {len(artigos)}.")
                return artigos
            else:
                print(f"[-] Erro na API: Status {resposta.status_code}")
                
        except Exception as e:
            print(f"[-] Falha na conexão: {e}")
            
        return []

