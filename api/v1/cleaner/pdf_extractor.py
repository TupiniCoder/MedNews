import requests
from pathlib import Path
import hashlib

class ExtractorPMC:
    def __init__(self, pasta_destino: str = "C:\\Users\\Daniel\\MedNews\\MedNews\\data\\artigos_medicos"):
        self.pasta_destino = Path(pasta_destino)
        self.pasta_destino.mkdir(parents=True, exist_ok=True)
    


    def baixar_pdf_europepmc(self, url_pdf: str) -> str | None:
        """
        Baixa um PDF direto do Europe PMC e salva na pasta especificada.
        Retorna o caminho absoluto do arquivo salvo ou None em caso de falha.
        """
        if not url_pdf or not url_pdf.startswith("http"):
            print("[-] URL inválida fornecida para download.")
            return None

        # 1. Prepara o diretório de destino
        diretorio = self.pasta_destino
        diretorio.mkdir(parents=True, exist_ok=True)

        # 2. Gera um nome de arquivo seguro e único baseado na URL
        # Ex: PMC9876543_a1b2c3.pdf
        id_base = url_pdf.split("/")[-2] if "PMC" in url_pdf else "artigo"
        url_hash = hashlib.md5(url_pdf.encode('utf-8')).hexdigest()[:6]
        nome_arquivo = f"{id_base}_{url_hash}.pdf"
        
        caminho_final = diretorio / nome_arquivo

        # 3. Headers amigáveis (Sempre recomendado, mesmo em APIs abertas)
        headers = {
            "User-Agent": "MedNews-Data-Ingestion-Pipeline/1.0"
        }

        print(f"[*] Iniciando download: {url_pdf}")
        
        try:
            # stream=True garante que o arquivo seja baixado em pedaços (chunks)
            with requests.get(url_pdf, headers=headers, stream=True, timeout=20) as resposta:
                resposta.raise_for_status()
                
                # Verificação de segurança: O servidor realmente entregou um PDF?
                content_type = resposta.headers.get("Content-Type", "")
                if "application/pdf" not in content_type:
                    print(f"[-] Falha: O link não retornou um PDF válido. Content-Type recebido: {content_type}")
                    return None

                # 4. Grava o arquivo no disco em blocos de 8KB
                with open(caminho_final, "wb") as arquivo:
                    for chunk in resposta.iter_content(chunk_size=8192):
                        if chunk:
                            arquivo.write(chunk)
                            
            print(f"[+] Sucesso! PDF salvo em: {caminho_final.absolute()}")
            return str(caminho_final.absolute())

        except requests.exceptions.HTTPError as e:
            print(f"[-] Erro HTTP ao tentar baixar o PDF: {e.response.status_code}")
        except requests.exceptions.ConnectionError:
            print("[-] Erro de conexão. Verifique sua internet ou a estabilidade do servidor.")
        except requests.exceptions.Timeout:
            print("[-] O servidor demorou muito para responder (Timeout).")
        except Exception as e:
            print(f"[-] Erro inesperado durante o download: {e}")

        return None
