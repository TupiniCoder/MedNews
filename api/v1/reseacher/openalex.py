"""
Módulo de busca de artigos médicos com licença CC‑BY no OpenAlex.
"""
from typing import Union, List, Dict, Any
import requests
import pyalex
from pyalex import Works
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class ResearchOpenAlex():
    def __init__(self, subject:str):
        self.subject = subject
        self.pyalex.config.api_key = os.getenv("KEY_OPENALEX")
        self.pyalex.config.email = os.getenv("EMAIL_OPENALEX")

    def openalex_articles(
        subject: str,
        per_page: int = 10,
        download_content: bool = True,
        save_dir: str = "artigos_medicos" # Novo parâmetro definindo a pasta
    ) -> Union[List[Any], List[Dict[str, Any]]]:
        """
        Busca artigos médicos abertos com licença CC-BY sobre um determinado assunto.
        """
        PUBLISHERS_LIVRES = (
        "P4310320527" # Frontiers Media SA
        "|P4310315561" # MDPI
        "|P4310315706" # Public Library of Science (PLOS)
        "|P4310319900" # Springer Nature (Puxa os braços OA deles, como BMC e Cureus)
        "|P4310319965" # BMC Medicine
        "|P4310315706" # PLOS Medicine
        "|P4310320257" # JAMA Network Open
        )

        filter_configs = {
                "title.search": subject, 
                "title_and_abstract.search":"Randomized|Randomised|Double-blind|Double-masked|Multicenter|Placebo-controlled|Systematic review|Meta-analysis|Prospective cohort",
                "concepts.id": "C71924100",     # A âncora de Medicina Humana  
                "type": "article",
                "primary_location.source.host_organization": PUBLISHERS_LIVRES,
                "citation_normalized_percentile.is_in_top_10_percent": True, # Metrica de qualidade do artigo
                "is_oa": True,
                "best_oa_location.license": "cc-by|cc0|pd|cc-by-sa",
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

        # Garante que a pasta de destino existe (cria se não existir)
        output_path = Path(save_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        enriched = []
        
        for w in works:
            pdf_path_saved = None
            html_text = None
            
            # Pega o ID do artigo (removendo a base da URL do OpenAlex) para nomear o arquivo
            work_id = w.get("id", "artigo_desconhecido").split("/")[-1]

            # Tenta obter a URL do PDF diretamente dos metadados do OpenAlex
            pdf_url = None
            if w.get('primary_location') and w['primary_location'].get('pdf_url'):
                pdf_url = w['primary_location']['pdf_url']

            if pdf_url:
                try:
                    # Fazemos o request diretamente para a URL do PDF
                    resp = requests.get(pdf_url, timeout=15)
                    resp.raise_for_status()
                    
                    # Define o caminho completo e salva o PDF em MODO BINÁRIO
                    caminho_arquivo = output_path / f"{work_id}.pdf"
                    with open(caminho_arquivo, "wb") as f:
                        f.write(resp.content)
                    
                    pdf_path_saved = str(caminho_arquivo)
                except Exception as e:
                    # Se falhar o download do PDF, deixamos a variável nula para tentar o HTML
                    pdf_path_saved = None

            # Se não conseguiu baixar o PDF, tenta extrair o HTML
            if not pdf_path_saved:
                try:
                    landing_url = None
                    if w.get('primary_location') and w['primary_location'].get('landing_page_url'):
                        landing_url = w['primary_location']['landing_page_url']
                    elif w.get('doi'):
                        landing_url = f"https://doi.org/{w['doi']}"

                    if landing_url:
                        resp = requests.get(landing_url, timeout=10)
                        resp.raise_for_status()
                        html_text = resp.text
                        
                        # NOVO: Salva o HTML no disco
                        caminho_html = output_path / f"{work_id}.html"
                        with open(caminho_html, "w", encoding="utf-8") as f:
                            f.write(html_text)
                            
                except Exception:
                    html_text = None

            enriched.append({
                "work": w,
                "pdf_saved_path": pdf_path_saved, 
                "html_content": html_text,
            })


        return enriched


