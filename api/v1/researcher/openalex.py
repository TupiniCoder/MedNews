import os
import requests
from pathlib import Path
from typing import Union, List, Dict, Any
import pyalex
from pyalex import Works 
from dotenv import load_dotenv
    
load_dotenv()

class ResearchOpenAlex:
    
    def __init__(self, subject: str):
        self.subject = subject
        pyalex.config.api_key = os.getenv("KEY_OPENALEX")
        pyalex.config.email = os.getenv("EMAIL")

    def openalex_articles(
        self,
        per_page: int = 10,
        download_content: bool = True,
        save_dir: str = "artigos_medicos" 
    ) -> Union[List[Any], List[Dict[str, Any]]]:
        """
        Busca artigos médicos abertos com licença CC-BY e 
        retorna metadados estruturados e os caminhos dos arquivos baixados.
        """
        # PUBLISHERS_LIVRES = (
        #     "P4310320527" # Frontiers Media SA
        #     "|P4310315561" # MDPI
        #     "|P4310315706" # Public Library of Science (PLOS)
        #     "|P4310319900" # Springer Nature
        #     "|P4310319965" # BMC Medicine
        #     "|P4310315706" # PLOS Medicine
        #     "|P4310320257" # JAMA Network Open
        # )

        COMMERCIAL_PUBLISHERS = (
        "P4310320990" #Elsevier
        "|P4310319965" #Springer Nature
        "|P4310320595" #Wiley
        "|P4310320953" #Taylor & Francis
        "|P431030017" #Sage Publications
        "|P4310311648" #Oxford University Press
        "|P4310311794" #Cambridge University Press
        "|P4310319881"  #IEEE
        )

        filter_configs = {
            "title.search": self.subject, # Usando o atributo da classe
            "title_and_abstract.search":"Randomized|Randomised|Double-blind|Double-masked|Multicenter|Placebo-controlled|Meta-analysis",
            "concepts.id": "C71924100",  
            "type": "article",
            "primary_location.source.host_organization": COMMERCIAL_PUBLISHERS,
            "is_oa": True,
            "has_pdf_url": True,
            "publication_year":'2026|2025|2024|2023|2022|2021|2020',
            "is_retracted": False
        }
        
        works = (
            Works()
            .filter(**filter_configs)
            .sort(publication_date="desc")
            .get(per_page=per_page)
        )

        if not download_content:
            return works

        output_path = Path(save_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        enriched = []
        
        for w in works:
            pdf_path_saved = None
            html_saved_path = None
            
            # ID do artigo
            work_id = w.get("id", "artigo_desconhecido").split("/")[-1]
            work_external_ids = w.get("ids", {})

            # ==========================================
            # EXTRAÇÃO ESTRUTURADA DE METADADOS
            # ==========================================
            title = w.get("title", "Título não disponível")
            doi = w.get("doi", "N/A")
            pmcid = work_external_ids.get("pmcid", "N/A")
            pub_date = w.get("publication_date", "N/A")
            
            # Extraindo o nome do Periódico (Journal)
            journal = "N/A"
            if w.get("primary_location") and w["primary_location"].get("source"):
                journal = w["primary_location"]["source"].get("display_name", "N/A")
                
            # Extraindo Autores (O OpenAlex aninha os nomes na chave 'authorships')
            authors_list = []
            for authorship in w.get("authorships", []):
                author_info = authorship.get("author", {})
                display_name = author_info.get("display_name")
                if display_name:
                    authors_list.append(display_name)
            authors = ", ".join(authors_list) if authors_list else "Autores não disponíveis"

            # ==========================================
            # LÓGICA DE DOWNLOAD
            # ==========================================
            pdf_url = None
            
            # 1. Verifica se a localização primária tem o link do PDF diretamente
            if w.get('primary_location'):
                pdf_url = w['primary_location'].get('pdf_url')

            # 2. Alternativa: Busca na melhor localização aberta (Nome correto: best_oa_location)
            if not pdf_url and w.get('best_oa_location'):
                pdf_url = w['best_oa_location'].get('pdf_url')
                
            # 3. Força Bruta: Varre todas as localizações (locations) conhecidas pelo OpenAlex
            if not pdf_url and w.get('locations'):
                for loc in w['locations']:
                    if loc and loc.get('pdf_url'):
                        pdf_url = loc['pdf_url']
                        break
            
            # (Opcional) 4. Fallback final pela chave open_access global
            if not pdf_url and w.get('open_access') and w['open_access'].get('oa_url'):
                oa_url = w['open_access']['oa_url']
                if oa_url.endswith('.pdf'):
                    pdf_url = oa_url

            # 2. Alternativa: Busca na melhor localização aberta (Nome correto: best_oa_location)
            if not pdf_url and w.get('best_oa_location'):
                pdf_url = w['best_oa_location'].get('pdf_url')
                
            # 3. Força Bruta: Varre todas as localizações (locations) conhecidas pelo OpenAlex
            if not pdf_url and w.get('locations'):
                for loc in w['locations']:
                    if loc and loc.get('pdf_url'):
                        pdf_url = loc['pdf_url']
                        break
            
            # (Opcional) 4. Fallback final pela chave open_access global
            if not pdf_url and w.get('open_access') and w['open_access'].get('oa_url'):
                oa_url = w['open_access']['oa_url']
                if oa_url.endswith('.pdf'):
                    pdf_url = oa_url
            
            if pdf_url:
                try:
                    resp = requests.get(pdf_url, timeout=15)
                    resp.raise_for_status()
                    
                    caminho_arquivo = output_path / f"{work_id}.pdf"
                    with open(caminho_arquivo, "wb") as f:
                        f.write(resp.content)
                    pdf_path_saved = str(caminho_arquivo)
                except Exception:
                    pdf_path_saved = None

            if not pdf_path_saved:
                try:
                    landing_url = None
                    
                    # 1. Busca a URL da página de destino na localização primária
                    if w.get('primary_location') and w['primary_location'].get('landing_page_url'):
                        landing_url = w['primary_location']['landing_page_url']
                    # 2. Fallback para o DOI se a URL explícita não existir
                    elif doi and doi != "N/A":
                        landing_url = doi 

                    if landing_url:
                        # Cabeçalho para simular um navegador comum e evitar bloqueios (403 Forbidden)
                        headers = {
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                        }
                        
                        resp = requests.get(landing_url, timeout=15, headers=headers)
                        resp.raise_for_status()
                        
                        # Corrige problemas onde o requests adivinha o encoding errado (ex: vira texto quebrado)
                        resp.encoding = resp.apparent_encoding
                        
                        caminho_html = output_path / f"{work_id}.html"
                        with open(caminho_html, "w", encoding="utf-8") as f:
                            f.write(resp.text)
                        html_saved_path = str(caminho_html)
                        
                except Exception:
                        html_saved_path = None

            # Montando o Dicionário de Retorno
            enriched.append({
                "id": work_id,
                "title": title,
                "authors": authors,
                "journal": journal,
                "publication_date": pub_date,
                "doi": doi,
                "pdf_url": pdf_url,
                "pdf_saved_path": pdf_path_saved, 
                "html_saved_path": html_saved_path,
                "url": pdf_url,
                "pmcid": pmcid,
            })

        return enriched