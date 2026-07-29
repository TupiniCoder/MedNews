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
        Prioriza XML (TEI) sobre PDF quando ambos disponíveis.
        """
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

        filter_configs_xml = {
            "title.search": self.subject, # Usando o atributo da classe
            "title_and_abstract.search":"Randomized|Randomised|Double-blind|Double-masked|Multicenter|Placebo-controlled|Meta-analysis",
            "concepts.id": "C71924100",  
            "type": "article",
            "primary_location.source.host_organization": COMMERCIAL_PUBLISHERS,
            "is_oa": True,
            "oa_status": "gold|hybrid|green",
            "has_content.grobid_xml": True|False,
            "has_content.pdf": True,
            "has_fulltext": True,
            "publication_year":'2026|2025|2024|2023|2022|2021|2020',
            "is_retracted": False
        }


        works_xml = (
            Works()
            .filter(**filter_configs_xml)
            .sort(publication_date="desc")
            .get(per_page=per_page)
        )

        if not download_content:
            return works_xml
     

        output_path = Path(save_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        for w in works_xml:
            return w