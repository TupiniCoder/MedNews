import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional

class GrobidExtractor:
    def __init__(self, host: str = "http://localhost:8070"):
        # Endpoint específico para processar o texto completo do PDF
        self.api_url = f"{host}/api/processFulltextDocument"

    def process_pdf(self, pdf_path: str) -> Optional[Dict[str, str]]:
        """
        Envia o PDF para o GROBID e retorna as seções estruturadas.
        """
        try:
            # GROBID exige que o arquivo seja enviado no parâmetro multipart 'input'
            with open(pdf_path, 'rb') as f:
                files = {'input': f}
                
                # Desativa algumas extrações pesadas para otimizar a velocidade, 
                # mantendo apenas o essencial para a leitura clínica
                data = {
                    'consolidateHeader': '0',
                    'consolidateCitations': '0',
                    'includeRawAffiliations': '0'
                }
                
                print(f"Enviando {pdf_path} para o GROBID...")
                response = requests.post(self.api_url, files=files, data=data)
                
            response.raise_for_status()
            
            # O GROBID retorna um XML, passamos para o parser
            return self._parse_tei_xml(response.text)
            
        except requests.exceptions.RequestException as e:
            print(f"Erro na comunicação com a API do GROBID: {e}")
            return None
        except FileNotFoundError:
            print(f"Arquivo não encontrado: {pdf_path}")
            return None

    def _parse_tei_xml(self, xml_content: str) -> Dict[str, str]:
        """
        Navega pelo XML TEI retornado pelo GROBID e extrai Título, Abstract e o Corpo do Texto limpo.
        """
        # Usamos o parser 'xml' (depende da biblioteca lxml instalada)
        soup = BeautifulSoup(xml_content, 'xml')
        
        # 1. Extração do Título
        title_tag = soup.find('titleStmt')
        title = title_tag.find('title').get_text(strip=True) if title_tag and title_tag.find('title') else "N/A"
        
        # 2. Extração do Abstract
        abstract_tag = soup.find('abstract')
        abstract_text = abstract_tag.get_text(separator=' ', strip=True) if abstract_tag else "N/A"
        
        # 3. Extração Inteligente do Corpo do Texto
        # O GROBID já separou o texto principal das referências e rodapés
        body_text = ""
        body_tag = soup.find('body')
        
        if body_tag:
            # O GROBID encapsula seções em <div> e parágrafos em <p>
            for div in body_tag.find_all('div'):
                # Captura o título da seção (Ex: '1. Introduction')
                head = div.find('head')
                if head:
                    body_text += f"\n--- {head.get_text(strip=True)} ---\n"
                
                # Captura os parágrafos limpos
                for p in div.find_all('p'):
                    body_text += p.get_text(separator=' ', strip=True) + "\n\n"

        return {
            "title": title,
            "abstract": abstract_text,
            "body": body_text.strip()
        }

# ==========================================
# TESTE DE EXECUÇÃO
# ==========================================
if __name__ == "__main__":
    extractor = GrobidExtractor()
    
    # Coloque o caminho do seu PDF de teste aqui
    caminho_pdf = r"C:\Users\Daniel\MedNews\artigos_medicos\W4392353344.pdf"
    
    resultado = extractor.process_pdf(caminho_pdf)
    
    if resultado:
        print("-" * 60)
        print(f"TÍTULO DO ARTIGO:\n{resultado['title']}\n")
        print(f"ABSTRACT:\n{resultado['abstract'][:300]}...\n")
        print(f"CORPO DO TEXTO (AMOSTRA):\n{resultado['body'][:800]}...")
        print("-" * 60)