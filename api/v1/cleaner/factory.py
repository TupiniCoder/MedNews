from .llama_parse import LlamaParseExtractor
from .pdf_extractor import ExtractorPDF
from .pmc_xml_extractor import PMCParser
from .openalex_xml_extractor import OpenAlexParser


class ExtractorFactory:
    """Roteia a extração de texto de artigos conforme o método desejado."""

    def __init__(self):
        self._extractors = {
            "pmc_xml": PMCParser(),
            "llama_parse": LlamaParseExtractor(),
            "pdf_download": ExtractorPDF(),
            "openalex_xml": OpenAlexParser()
        }

    def extract_text(self, source: str, method: str = "pmc_xml") -> str | None:
        """
        Extrai texto de um artigo a partir de uma origem (URL, PMCID ou caminho local).

        Args:
            source: URL do PDF/XML, PMCID (ex: 'PMC13183547') ou caminho de arquivo local.
            method: Método de extração. Valores aceitos:
                - "pmc_xml"     -> source deve ser um PMCID. Usa API XML do Europe PMC.
                - "openalex_xml" -> source deve ser a URL do XML do OpenAlex. Usa API XML do OpenAlex.
                - "llama_parse" -> se source for URL, faz download do PDF com ExtractorPDF
                                  e depois extrai com LlamaParse; se for caminho local,
                                  extrai diretamente.
                - "pdf_download"-> apenas baixa o PDF da URL (não extrai texto).

        Returns:
            Texto extraído (str) ou None em caso de falha.
        """
        if method == "pmc_xml":
            parser = self._extractors["pmc_xml"]
            return parser.extrair_texto_oficial(source)
        
        elif method == "openalex_xml":
            parser = self._extractors["openalex_xml"]
            return parser.extrair_texto_oficial(source)

        elif method == "llama_parse":
            llama = self._extractors["llama_parse"]
            if source.startswith("http"):
                # Etapa 1: baixar o PDF
                downloader = self._extractors["pdf_download"]
                pdf_path = downloader.baixar_pdf(source)
                if not pdf_path:
                    return None
                # Etapa 2: extrair texto do PDF baixado
                return llama.process_pdf(pdf_path)
            else:
                # source já é um caminho local
                return llama.process_pdf(source)

        elif method == "pdf_download":
            downloader = self._extractors["pdf_download"]
            return downloader.baixar_pdf(source)

        else:
            raise ValueError(f"Método de extração desconhecido: {method}")

    def download_pdf(self, url: str) -> str | None:
        """Baixa um PDF da URL fornecida e retorna o caminho do arquivo salvo."""
        return self._extractors["pdf_download"].baixar_pdf(url)
