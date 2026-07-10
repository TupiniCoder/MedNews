import requests
from bs4 import BeautifulSoup

class PMCParser:
    """
    Extrator de texto puro para artigos médicos utilizando a API REST (XML) oficial do Europe PMC.
    Substitui a necessidade de processamento local de PDFs.
    """
    
    def __init__(self, timeout: int = 15):
        # Isola a URL base e parâmetros padrão no construtor
        self.base_url = "https://www.ebi.ac.uk/europepmc/webservices/rest"
        self.timeout = timeout
        
        # O User-Agent nativo para evitar ser confundido com um bot malicioso
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/xml"
        }

    def extrair_texto_oficial(self, pmcid: str) -> str | None:
        """
        Baixa o artigo em XML oficial da API e extrai apenas o texto limpo do corpo (body).
        
        Args:
            pmcid (str): O identificador PubMed Central do artigo (ex: 'PMC13183547').
            
        Returns:
            str | None: O texto contínuo do artigo, ou None se falhar.
        """
        if not pmcid:
            print("[-] Erro: PMCID não fornecido para extração.")
            return None

        # Constrói a rota oficial
        url_xml = f"{self.base_url}/{pmcid}/fullTextXML"
        print(f"[*] Baixando texto puro (XML) do artigo {pmcid}...")
        
        try:
            # Envia a requisição com o cabeçalho seguro
            resposta = requests.get(url_xml, headers=self.headers, timeout=self.timeout)
            
            # Garante que erros HTTP (como 404 ou 500) disparem uma exceção
            resposta.raise_for_status()
            
            # Transforma o XML em um objeto manipulável
            soup = BeautifulSoup(resposta.content, "xml")
            
            # Isola o miolo do artigo
            body = soup.find("body")
            
            if body:
                # Extrai o texto perfeitamente formatado
                texto_limpo = body.get_text(separator="\n", strip=True)
                print("[+] Sucesso! Texto extraído em milissegundos.")
                print(texto_limpo[:500] + "...\n[+] Texto completo extraído com sucesso.")
                return texto_limpo
            else:
                print(f"[-] O artigo {pmcid} não possui a tag <body> (Pode ser apenas um abstract).")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"[-] Erro de rede ao acessar a API para {pmcid}: {e}")
        except Exception as e:
            print(f"[-] Falha inesperada na extração via XML para {pmcid}: {e}")
            
        return None