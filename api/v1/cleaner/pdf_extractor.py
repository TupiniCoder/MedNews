import asyncio
import json
import os
import hashlib
import re
from urllib.parse import urljoin
import requests
from playwright.async_api import async_playwright
from playwright_stealth import Stealth 

class WebPDFExtractor:
    
    def __init__(self, default_output_dir: str = "./artigos_medicos/pdfs_extraidos"):
        self.default_output_dir = default_output_dir
        os.makedirs(self.default_output_dir, exist_ok=True)

    def _gerar_nome_seguro(self, url: str) -> str:
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()[:6]
        nome_base = url.split("/")[-2] if url.endswith("/") else url.split("/")[-1]
        nome_limpo = "".join(c for c in nome_base if c.isalnum() or c in ('-', '_')).strip()
        if len(nome_limpo) < 4 or nome_limpo.lower() == "full":
            nome_limpo = "artigo"
        return f"{nome_limpo}_{url_hash}.pdf"

    def _buscar_pdf_via_unpaywall(self, doi_ou_url: str) -> str | None:
        """Limpa o DOI com Regex e consulta a API do Unpaywall."""
        match = re.search(r'(10\.\d{4,9}/[-._;()/:A-Z0-9]+)', doi_ou_url, re.IGNORECASE)
        if not match:
            return None
            
        doi_limpo = match.group(1).rstrip('.')
        email = os.getenv("EMAIL_OPENALEX", "mednews@contato.com") 
        url_api = f"https://api.unpaywall.org/v2/{doi_limpo}?email={email}"
        
        print(f"\n[*] [Unpaywall] Consultando espelho livre para o DOI: {doi_limpo}")
        try:
            resposta = requests.get(url_api, timeout=10)
            if resposta.status_code == 200:
                dados = resposta.json()
                best_oa = dados.get("best_oa_location", {})
                if best_oa and best_oa.get("url_for_pdf"):
                    return best_oa["url_for_pdf"]
        except Exception as e:
            print(f"[-] [Unpaywall] Falha na API: {e}")
            
        return None

    def extract_from_url(self, target_url: str, custom_selectors: list[str] = None) -> str | None:
        if not target_url: return None

        payload = {
            "target_url": target_url,
            "output_directory": self.default_output_dir,
            "fallback_selectors": custom_selectors or [
                "a[id='pdfLink']", 
                "a.pdf-download-btn", 
                "a:has-text('Download study')",
                "button[id='download-pdf']",
                "deep=a[href*='/pdf']",
                "deep=a:has-text('PDF')",
                "deep=a[title*='PDF' i]",
                "deep=a[class*='pdf' i]"
            ]
        }
        
        try:
            return asyncio.run(self._process_async_extraction(json.dumps(payload)))
        except Exception as e:
            print(f"[-] Erro fatal no executor assíncrono: {e}")
            return None

    async def _process_async_extraction(self, command_json_str: str) -> str | None:
        comando = json.loads(command_json_str)
        url_alvo = comando["target_url"]
        diretorio_saida = comando["output_directory"]
        seletores_dica = comando["fallback_selectors"]
        
        caminho_final = os.path.join(diretorio_saida, self._gerar_nome_seguro(url_alvo))

        # ==========================================
        # PASSO 1: O ATALHO (Unpaywall)
        # ==========================================
        url_direta = self._buscar_pdf_via_unpaywall(url_alvo)
        if url_direta:
            print(f"[+] [Unpaywall] Sucesso! Baixando do espelho: {url_direta}")
            return self._baixar_arquivo(url_direta, caminho_final)

        # ==========================================
        # PASSO 2: FORÇA BRUTA (Headful Playwright)
        # ==========================================
        print(f"[*] [Playwright] Abrindo navegador VISÍVEL para encarar o Cloudflare...")
        async with async_playwright() as p:
            # headless=False é a chave aqui. O navegador vai piscar na sua tela.
            browser = await p.chromium.launch(
                headless=False, 
                args=["--disable-popup-blocking", "--disable-notifications", "--no-sandbox"]
            )
            context = await browser.new_context(accept_downloads=True, locale="pt-BR")
            page = await context.new_page()
            await Stealth().apply_stealth_async(page)
            
            url_pdf_encontrada = None

            def intercept_response(response):
                if "application/pdf" in response.headers.get("content-type", ""):
                    setattr(page, "pdf_interceptado", response.url)
            page.on("response", intercept_response)

            try:
                await page.goto(url_alvo, wait_until="domcontentloaded", timeout=45000)
                
                # Aguardamos 10s cravados. Se tiver Cloudflare, você vai ver ele rodando (e passando).
                print("[*] Aguardando 10s para a página estabilizar...")
                await page.wait_for_timeout(10000)

                if hasattr(page, "pdf_interceptado") and page.pdf_interceptado:
                    url_pdf_encontrada = page.pdf_interceptado
                    print(f"[+] Interceptado na rede: {url_pdf_encontrada}")

                if not url_pdf_encontrada:
                    url_pdf_bruta = await page.evaluate("""() => {
                        let links = Array.from(document.querySelectorAll('a')).map(a => a.href).filter(href => href.toLowerCase().includes('.pdf') || href.toLowerCase().includes('/pdf'));
                        if (links.length > 0) return links[0];
                        let iframe = document.querySelector('iframe[src*="pdf"], iframe[id*="pdf"], embed[type="application/pdf"]');
                        if (iframe) return iframe.src;
                        return null;
                    }""")
                    if url_pdf_bruta:
                        url_pdf_encontrada = urljoin(url_alvo, url_pdf_bruta)

                if not url_pdf_encontrada:
                    for seletor in seletores_dica:
                        elemento = page.locator(seletor).first
                        if await elemento.count() > 0:
                            href = await elemento.get_attribute("href")
                            if href and ("pdf" in href.lower()):
                                url_pdf_encontrada = urljoin(url_alvo, href)
                                break
                            
                            try:
                                async with page.expect_download(timeout=15000) as download_info:
                                    await elemento.click(force=True)
                                download = await download_info.value
                                await download.save_as(caminho_final)
                                await browser.close()
                                return caminho_final
                            except Exception:
                                pass

            except Exception as e:
                if "Download is starting" in str(e):
                    url_pdf_encontrada = url_alvo 
                else:
                    print(f"[-] Erro na navegação: {e}")
            finally:
                await browser.close()

        # ==========================================
        # PASSO 3: DOWNLOAD FINAL
        # ==========================================
        if url_pdf_encontrada:
            return self._baixar_arquivo(url_pdf_encontrada, caminho_final)
            
        print("[-] Falha geral: O PDF não foi encontrado em nenhuma etapa.")
        return None

    def _baixar_arquivo(self, url: str, caminho: str) -> str | None:
        """Método auxiliar enxuto para fazer o download físico usando requests."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        }
        try:
            resposta = requests.get(url, headers=headers, stream=True, timeout=20)
            resposta.raise_for_status()
            
            # Se a revista bloquear e mandar o HTML do paywall, abortamos
            if "text/html" in resposta.headers.get("Content-Type", ""):
                print("[-] Paywall interceptou o download direto.")
                return None
                
            with open(caminho, "wb") as f:
                for chunk in resposta.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"[SUCCESS] Arquivo salvo: {caminho}")
            return caminho
        except Exception as e:
            print(f"[-] Erro no request final: {e}")
            return None