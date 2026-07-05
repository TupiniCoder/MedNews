import asyncio
import json
import os
from urllib.parse import urljoin
import requests
from playwright.async_api import async_playwright

async def extrair_pdf_da_pagina(comando_json_str: str):
    """
    Recebe um comando JSON, acessa a landing page e tenta extrair o PDF
    utilizando heurísticas e navegação automatizada.
    """
    # 1. Parse do Comando
    try:
        comando = json.loads(comando_json_str)
        url_alvo = comando.get("target_url")
        diretorio_saida = comando.get("output_directory", "./pdfs_extraidos")
        seletores_dica = comando.get("fallback_selectors", ["a[href$='.pdf']"])
        
        if not url_alvo:
            raise ValueError("URL alvo não fornecida no JSON.")
            
    except json.JSONDecodeError:
        print("Erro: JSON inválido.")
        return False

    # Garante que o diretório existe
    os.makedirs(diretorio_saida, exist_ok=True)
    nome_arquivo = url_alvo.split("/")[-2] if url_alvo.endswith("/") else url_alvo.split("/")[-1]
    nome_arquivo = f"{nome_arquivo[:50]}.pdf" # Limita o tamanho do nome
    caminho_final = os.path.join(diretorio_saida, nome_arquivo)

    print(f"[*] Iniciando caçada ao PDF na URL: {url_alvo}")

    # 2. Inicializa o Navegador Headless
    async with async_playwright() as p:
        # Iniciamos o Chromium. O 'headless=True' significa que ele roda invisível.
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(accept_downloads=True)
        page = await context.new_page()
        
        url_pdf_encontrada = None

        # ESTRATÉGIA A: Interceptar requisições de rede
        # Muitas páginas carregam o PDF em um iframe invisível ou fazem um redirect.
        # Vamos "escutar" a rede para ver se algum arquivo .pdf passa por lá.
        page.on("response", lambda response: 
                setattr(page, "pdf_interceptado", response.url) 
                if ".pdf" in response.url.lower() and "application/pdf" in response.headers.get("content-type", "")
                else None)

        try:
            # Acessa a página aguardando que o conteúdo principal carregue
            await page.goto(url_alvo, wait_until="domcontentloaded", timeout=30000)
            
            # Dá um tempo extra para scripts assíncronos (AJAX) da revista rodarem
            await page.wait_for_timeout(3000)

            # Verifica se a Estratégia A pegou algo
            if hasattr(page, "pdf_interceptado") and page.pdf_interceptado:
                url_pdf_encontrada = page.pdf_interceptado
                print(f"[+] PDF interceptado na rede: {url_pdf_encontrada}")

            # ESTRATÉGIA B: Buscar Links na Página (Scraping Inteligente)
            if not url_pdf_encontrada:
                print("[*] Buscando links na estrutura da página...")
                
                # Vamos injetar JavaScript para caçar URLs que terminem em .pdf
                hrefs = await page.evaluate("""() => {
                    return Array.from(document.querySelectorAll('a'))
                                .map(a => a.href)
                                .filter(href => href.toLowerCase().includes('.pdf'));
                }""")
                
                if hrefs:
                    # Pega o primeiro link com cara de PDF
                    url_bruta = hrefs[0]
                    # Transforma caminhos relativos (ex: /artigo/file.pdf) em URL completa
                    url_pdf_encontrada = urljoin(url_alvo, url_bruta)
                    print(f"[+] Link PDF encontrado na página: {url_pdf_encontrada}")
                    
            # ESTRATÉGIA C: Forçar o clique e aguardar o evento de download
            # Útil para botões que disparam downloads sem ter o href explícito.
            if not url_pdf_encontrada:
                 print("[*] Tentando clicar nos seletores fornecidos para forçar download...")
                 for seletor in seletores_dica:
                     elemento = await page.locator(seletor).first
                     if await elemento.count() > 0:
                         print(f"[*] Clicando no elemento: {seletor}")
                         # Inicia a escuta de download ANTES de clicar
                         async with page.expect_download() as download_info:
                             await elemento.click()
                         download = await download_info.value
                         await download.save_as(caminho_final)
                         print(f"[+] PDF baixado com sucesso via clique: {caminho_final}")
                         await browser.close()
                         return True

        except Exception as e:
            print(f"[-] Erro durante a navegação Playwright: {e}")
        finally:
            await browser.close()

    # 3. O Download Real (se as estratégias A ou B acharam a URL)
    if url_pdf_encontrada:
        print(f"[*] Baixando o arquivo da URL encontrada...")
        try:
            # Usamos o requests normal aqui porque já temos a URL limpa do arquivo
            headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
            resposta = requests.get(url_pdf_encontrada, headers=headers, stream=True, timeout=15)
            resposta.raise_for_status()
            
            # Verifica se o que voltou é realmente um PDF
            if "application/pdf" not in resposta.headers.get("Content-Type", ""):
                 print("[-] Aviso: A URL encontrada não retornou um arquivo PDF genuíno.")
                 return False

            with open(caminho_final, "wb") as f:
                for chunk in resposta.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            print(f"[SUCCESS] Arquivo salvo em: {caminho_final}")
            return True
            
        except Exception as e:
            print(f"[-] Erro no request final de download: {e}")
            return False
            
    print("[-] Falha: Não foi possível localizar ou baixar o PDF nesta página.")
    return False

# ==========================================
# TESTE DE EXECUÇÃO
# ==========================================
if __name__ == "__main__":
    # Exemplo do JSON que seu sistema orquestrador enviaria
    comando_teste = json.dumps({
        "action": "extract_pdf",
        "target_url": "https://www.frontiersin.org/articles/10.3389/fnut.2024.1331172/full",
        "output_directory": r"data\artigos_medicos"
    })
    
    # Executa a rotina assíncrona
    asyncio.run(extrair_pdf_da_pagina(comando_teste))