import requests
from typing import List, Dict
import re

class EuropePMC:
    def __init__(self):
        self.base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

    def search_articles(self, query: str, page: int = 1, page_size: int = 10) -> List[Dict[str, str]]:

        filtro_evidencia = (
            '(PUB_TYPE:"Randomized Controlled Trial" OR '
            'PUB_TYPE:"Systematic Review" OR '
            'PUB_TYPE:"Meta-Analysis" OR '
            'PUB_TYPE:"Practice Guideline")'
        )

        query_blindada = f'({query}) AND {filtro_evidencia} AND (OPEN_ACCESS:Y)'

        tamanho_busca = page * page_size
        
        params = {
            "query": query_blindada,
            "format": "json",
            "resultType": "core", # "core" é obrigatório para trazer o abstract e URLs do PDF
            "cursorMark": "*",    # Cursor inicial
            "pageSize": tamanho_busca
        }
        
        try:
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
            resposta = requests.get(self.base_url, params=params, headers=headers, timeout=15)
            resposta.raise_for_status()
            
            dados = resposta.json()
            articles = dados.get("resultList", {}).get("result", [])

            inicio = (page - 1) * page_size
            artigos_da_pagina = articles[inicio:tamanho_busca]
            
            return artigos_da_pagina
            
        except Exception as e:
            print(f"[-] Erro ao buscar no Europe PMC: {e}")
            return []