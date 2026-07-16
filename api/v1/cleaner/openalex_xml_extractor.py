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
        # 1. Encontra a tag principal do texto (ignora o teiHeader automaticamente)
        corpo_artigo = soup.find("text")
        if not corpo_artigo:
            print("[-] Não foi possível encontrar a tag <text> com o miolo do artigo.")
            return None

        # 2. Limpeza Avançada: Remove elementos indesejados de dentro do corpo antes de extrair o texto
        # Remove as tags de citações numéricas/bibliográficas (ex:, [2-5]) do meio das frases
        for ref in corpo_artigo.find_all("ref", type="bibr"):
            ref.decompose()  # Decompose deleta a tag e o texto dela do XML na memória

        # Remove notas de rodapé ou tabelas flutuantes que possam poluir a leitura sequencial
        for note in corpo_artigo.find_all("note", place="foot"):
            note.decompose()

        # 3. Captura e estrutura o texto por seções (divs)
        texto_limpo_linhas = []
        
        # Buscamos as divs que estão estritamente dentro do corpo do texto
        divs_do_miolo = corpo_artigo.find_all("div")
        
        for div in divs_do_miolo:
            # Se a div tiver um título de seção (ex: Introduction, Methods)
            if div.find("head"):
                titulo_secao = div.find("head").text.strip()
                texto_limpo_linhas.append(f"\n--- {titulo_secao} ---")
            
            # Pega apenas os parágrafos desta seção específica
            for p in div.find_all("p"):
                texto_paragrafo = p.text.strip()
                if texto_paragrafo:
                    texto_limpo_linhas.append(texto_paragrafo)

        # 4. Se por acaso o artigo não usou <div>, pegamos todos os <p> do <text> como plano B
        if not texto_limpo_linhas:
            for p in corpo_artigo.find_all("p"):
                texto_paragrafo = p.text.strip()
                if texto_paragrafo:
                    texto_limpo_linhas.append(texto_paragrafo)

        # Junta todo o miolo estruturado
        miolo_final = "\n".join(texto_limpo_linhas)
        return miolo_final