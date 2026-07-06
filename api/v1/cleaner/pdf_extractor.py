import asyncio
import json
import os
from urllib.parse import urljoin
import requests
from playwright.async_api import async_playwright
from typing import Optional, List

class WebPDFExtractor:
    """
    Extrator automatizado que utiliza Headless Browser para caçar 
    e fazer download de PDFs escondidos em páginas HTML (Landing Pages).
    """
    
    def __init__(self, default_output_dir: str = "data/artigos_medicos"):
        self.default_output_dir = default_output_dir
        # Garante que o diretório padrão exista ao instanciar a classe
        os.makedirs(self.default_output_dir, exist_ok=True)

    def extract_from_url(self, target_url: str, custom_selectors: List[str] = None) -> Optional[str]:
        """
        Método público síncrono. Monta o payload JSON e gerencia o ambiente assíncrono.
        Retorna o caminho do PDF salvo ou None se falhar.
        """
        if not target_url:
            return None

        # Monta o payload estruturado isolando a regra de negócio
        payload = {
            "target_url": target_url,
            "output_directory": self.default_output_dir,
            "fallback_selectors": custom_selectors or [
                "a[href$='.pdf']", 
                "a:contains('Download PDF')", 
                "a:contains('PDF')",
                "button:contains('PDF')"
            ]
        }
        
        # Executa o motor assíncrono bloqueando a thread atual até terminar
        try:
            caminho_salvo = asyncio.run(self._process_async_extraction(json.dumps(payload)))
            return caminho_salvo
        except Exception as e:
            print(f"Erro fatal na execução do Playwright: {e}")
            return None

    async def _process_async_extraction(self, command_json_str: str) -> Optional[str]:
        """
        Motor privado assíncrono. Executa o Playwright.
        """
        comando = json.loads(command_json_str)
        url_alvo = comando["target_url"]
        diretorio_saida = comando["output_directory"]
        seletores_dica = comando["fallback_selectors"]
        
        # Gera um nome de arquivo seguro
        nome_arquivo = url_alvo.split("/")[-2] if url_alvo.endswith("/") else url_alvo.split("/")[-1]
        nome_arquivo = "".join(c for c in nome_arquivo if c.isalnum() or c in ('-', '_')).strip()
        caminho_final = os.path.join(diretorio_saida, f"{nome_arquivo[:50]}.pdf")

        print(f"[*] [WebPDFExtractor] Iniciando caçada na URL: {url_alvo}")

        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(accept_downloads=True)
            page = await context.new_page()
            
            url_pdf_encontrada = None

            # Estratégia A: Interceptar na rede
            page.on("response", lambda response: 
                    setattr(page, "pdf_interceptado", response.url) 
                    if ".pdf" in response.url.lower() and "application/pdf" in response.headers.get("content-type", "")
                    else None)

            try:
                await page.goto(url_alvo, wait_until="domcontentloaded", timeout=30000)
                await page.wait_for_timeout(3000) # Fôlego para o AJAX da revista

                if hasattr(page, "pdf_interceptado") and page.pdf_interceptado:
                    url_pdf_encontrada = page.pdf_interceptado
                
                # Estratégia B: Varrer o DOM em busca de hrefs com .pdf
                if not url_pdf_encontrada:
                    hrefs = await page.evaluate("""() => {
                        return Array.from(document.querySelectorAll('a'))
                                    .map(a => a.href)
                                    .filter(href => href.toLowerCase().includes('.pdf'));
                    }""")
                    if hrefs:
                        url_pdf_encontrada = urljoin(url_alvo, hrefs[0])

                # Estratégia C: Clicar para forçar o download
                if not url_pdf_encontrada:
                     for seletor in seletores_dica:
                         elemento = await page.locator(seletor).first
                         if await elemento.count() > 0:
                             async with page.expect_download(timeout=15000) as download_info:
                                 await elemento.click()
                             download = await download_info.value
                             await download.save_as(caminho_final)
                             await browser.close()
                             return caminho_final

            except Exception as e:
                print(f"[-] [WebPDFExtractor] Navegação interrompida: {e}")
            finally:
                await browser.close()

        # O Download final via Requests (Se A ou B funcionaram)
        if url_pdf_encontrada:
            try:
                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                resposta = requests.get(url_pdf_encontrada, headers=headers, stream=True, timeout=15)
                resposta.raise_for_status()
                
                if "application/pdf" not in resposta.headers.get("Content-Type", ""):
                     return None

                with open(caminho_final, "wb") as f:
                    for chunk in resposta.iter_content(chunk_size=8192):
                        f.write(chunk)
                return caminho_final
                
            except Exception as e:
                print(f"[-] [WebPDFExtractor] Falha no download do arquivo: {e}")
                return None
                
        return None