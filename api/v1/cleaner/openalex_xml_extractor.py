import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
import os
import gzip 
from collections import Counter

load_dotenv()

class OpenAlexParser:
    """
    Extrator de texto puro para artigos acadêmicos utilizando a API REST (XML) oficial do OpenAlex.
    """
    
    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        # Deixamos o cabeçalho limpo para o requests negociar a descompactação nativa
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Encoding": "gzip, deflate", # Informa ao servidor que aceitamos gzip
            "mailto": os.getenv("EMAIL")
        }

    def extrair_texto_oficial(self, url_xml: str) -> str | None:
        if not url_xml:
            print("[-] Erro: URL do XML não fornecida.")
            return None

        print(f"[*] Baixando texto puro (XML) do artigo...")
        
        try:
            url_montada = f"{url_xml}?api_key={os.getenv('KEY_OPENALEX')}"
            resposta = requests.get(url_montada, headers=self.headers, timeout=self.timeout)
            resposta.raise_for_status()
            
            conteudo_bruto = resposta.content
            
            # --- DETECÇÃO E DESCOMPACTAÇÃO GZIP ---
            # Verifica se os primeiros bytes mágicos correspondem a um arquivo Gzip (\x1f\x8b)
            if conteudo_bruto.startswith(b'\x1f\x8b'):
                print("[*] Conteúdo compactado detectado (Gzip). Descompactando...")
                conteudo_xml = gzip.decompress(conteudo_bruto)
            else:
                conteudo_xml = conteudo_bruto

            print(f"[*] Tamanho do XML após descompactação: {len(conteudo_xml)} bytes.")

            # Transforma o XML usando o parser correto
            soup = BeautifulSoup(conteudo_xml, "lxml-xml")
            texto_limpo = self._extrair_apenas_o_miolo(soup)
            print(texto_limpo[:1000])  # Mostra os primeiros 1000 caracteres do texto extraído
            return texto_limpo

        except requests.exceptions.RequestException as e:
            print(f"[-] Erro ao baixar o XML: {e}")
            return None


    def _extrair_apenas_o_miolo(self, soup: BeautifulSoup) -> str | None:
        corpo = soup.find("body")
        
        if not corpo:
            corpo = soup.find("text")
            
        if not corpo:
            print("[-] Não foi possível encontrar a tag principal com o miolo do artigo (<body> ou <text>).")
            return None

        back_section = soup.find("back")
        if back_section:
            back_section.decompose()

        for lixo in corpo.find_all(["figure", "table", "formula"]):
            lixo.decompose()

        
        texto_sujo = corpo.get_text(separator="\n\n", strip=True)

        import re
        texto_limpo = re.sub(r'\[\s*\d+(?:\s*,\s*\d+)*\s*\]', '', texto_sujo)
        
        texto_limpo = re.sub(r'\n{3,}', '\n\n', texto_limpo)

        return texto_limpo.strip()