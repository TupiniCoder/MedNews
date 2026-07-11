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

    def _merge_works(self, works_xml, works_pdf) -> List[Dict[str, Any]]:
        """
        Combina resultados das duas consultas, priorizando XML.
        Usado quando download_content=False.
        """
        merged = {}
        
        # Primeiro adiciona os com XML (prioridade)
        for w in works_xml:
            work_id = w.get("id", "").split("/")[-1]
            merged[work_id] = w
        
        # Depois adiciona os com PDF, se não existir XML
        for w in works_pdf:
            work_id = w.get("id", "").split("/")[-1]
            if work_id not in merged:
                merged[work_id] = w
        
        return list(merged.values())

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
        
        # ── PRIMEIRA CONSULTA: Artigos com XML (TEI) ──
        works_xml = (
            Works()
            .filter(**filter_configs)
            .sort(publication_date="desc")
            .get(per_page=per_page)
        )

        # ── SEGUNDA CONSULTA: Artigos com PDF (sem XML) ──
        works_pdf = (
            Works()
            .filter(**filter_configs)
            .sort(publication_date="desc")
            .get(per_page=per_page)
        )

        if not download_content:
            # Combina resultados, priorizando XML
            return self._merge_works(works_xml, works_pdf)

        output_path = Path(save_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        enriched = []
        processed_ids = set()  # Para evitar duplicatas

        # Processa primeiro os trabalhos com XML
        for w in works_xml:
            work_id = w.get("id", "artigo_desconhecido").split("/")[-1]
            if work_id in processed_ids:
                continue
            processed_ids.add(work_id)

            work_external_ids = w.get("ids", {})
            title = w.get("title", "Título não disponível")
            doi = w.get("doi", "N/A")
            pmcid = work_external_ids.get("pmcid", "N/A")
            pub_date = w.get("publication_date", "N/A")
            
            journal = "N/A"
            if w.get("primary_location") and w["primary_location"].get("source"):
                journal = w["primary_location"]["source"].get("display_name", "N/A")
                
            authors_list = []
            for authorship in w.get("authorships", []):
                author_info = authorship.get("author", {})
                display_name = author_info.get("display_name")
                if display_name:
                    authors_list.append(display_name)
            authors = ", ".join(authors_list) if authors_list else "Autores não disponíveis"

            # Tenta obter URL do TEI (XML)
            tei_url = None
            xml_saved_path = None
            try:
                tei_url = w.tei.url
            except Exception:
                pass

            # Tenta obter URL do PDF como fallback
            pdf_url = None
            pdf_saved_path = None
            try:
                pdf_url = w.pdf.url
            except Exception:
                pass

            # Prioridade: XML > PDF
            if tei_url:
                try:
                    resp = requests.get(tei_url, timeout=15)
                    resp.raise_for_status()
                    caminho_arquivo = output_path / f"{work_id}.xml"
                    with open(caminho_arquivo, "wb") as f:
                        f.write(resp.content)
                    xml_saved_path = str(caminho_arquivo)
                except Exception:
                    xml_saved_path = None

            # Se não conseguiu XML, tenta PDF
            if not xml_saved_path and pdf_url:
                try:
                    resp = requests.get(pdf_url, timeout=15)
                    resp.raise_for_status()
                    caminho_arquivo = output_path / f"{work_id}.pdf"
                    with open(caminho_arquivo, "wb") as f:
                        f.write(resp.content)
                    pdf_saved_path = str(caminho_arquivo)
                except Exception:
                    pdf_saved_path = None

            enriched.append({
                "id": work_id,
                "title": title,
                "authors": authors,
                "journal": journal,
                "publication_date": pub_date,
                "doi": doi,
                "pdf_url": pdf_url,
                "tei_url": tei_url,
                "pdf_saved_path": pdf_saved_path,
                "xml_saved_path": xml_saved_path,
                "url": tei_url or pdf_url,
                "pmcid": pmcid,
            })

        # Processa trabalhos com PDF (que não foram processados via XML)
        for w in works_pdf:
            work_id = w.get("id", "artigo_desconhecido").split("/")[-1]
            if work_id in processed_ids:
                continue
            processed_ids.add(work_id)

            work_external_ids = w.get("ids", {})
            title = w.get("title", "Título não disponível")
            doi = w.get("doi", "N/A")
            pmcid = work_external_ids.get("pmcid", "N/A")
            pub_date = w.get("publication_date", "N/A")
            
            journal = "N/A"
            if w.get("primary_location") and w["primary_location"].get("source"):
                journal = w["primary_location"]["source"].get("display_name", "N/A")
                
            authors_list = []
            for authorship in w.get("authorships", []):
                author_info = authorship.get("author", {})
                display_name = author_info.get("display_name")
                if display_name:
                    authors_list.append(display_name)
            authors = ", ".join(authors_list) if authors_list else "Autores não disponíveis"

            # Tenta obter URL do PDF
            pdf_url = None
            pdf_saved_path = None
            try:
                pdf_url = w.pdf.url
            except Exception:
                pass

            if pdf_url:
                try:
                    resp = requests.get(pdf_url, timeout=15)
                    resp.raise_for_status()
                    caminho_arquivo = output_path / f"{work_id}.pdf"
                    with open(caminho_arquivo, "wb") as f:
                        f.write(resp.content)
                    pdf_saved_path = str(caminho_arquivo)
                except Exception:
                    pdf_saved_path = None

            enriched.append({
                "id": work_id,
                "title": title,
                "authors": authors,
                "journal": journal,
                "publication_date": pub_date,
                "doi": doi,
                "pdf_url": pdf_url,
                "tei_url": None,
                "pdf_saved_path": pdf_saved_path,
                "xml_saved_path": None,
                "url": pdf_url,
                "pmcid": pmcid,
            })

        return enriched
