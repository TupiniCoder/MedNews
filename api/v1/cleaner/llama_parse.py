import os
from pathlib import Path
from dotenv import load_dotenv
from llama_parse import LlamaParse

class LlamaParseExtractor:
    def __init__(self):
        # Força o recarregamento do .env (como aprendemos com o problema do cache)
        caminho_env = Path(__file__).resolve().parent.parent.parent.parent / '.env'
        load_dotenv(caminho_env, override=True)
        
        self.api_key = os.getenv("LLAMA_API_KEY")
        if not self.api_key:
            raise ValueError("[-] ERRO: Chave LLAMA_API_KEY não encontrada.")

        # Configurando o motor do LlamaParse
        self.parser = LlamaParse(
            api_key=self.api_key,
            result_type="markdown",  # Formato ideal para consumo por LLMs
            verbose=False,
            language="en",           # Literatura médica primária é em inglês
            
            # O INSTRUÇÃO DE OURO: O que manter e o que descartar
            system_prompt="""
            You are parsing a medical scientific article.
            Extract ONLY the main body text (abstract, introduction, methods, results, discussion, conclusion).
            STRICTLY IGNORE and EXCLUDE the following:
            - Images, figures, graphs, and charts.
            - Tables and their captions.
            - Page numbers, headers, and footers.
            - The 'References' or 'Bibliography' section at the end of the document.
            - Author affiliations, contact info, and acknowledgments.
            Return clean, continuous markdown text optimized for LLM ingestion.
            """
        )

    def process_pdf(self, file_path: str) -> str | None:
        """Envia o PDF para a nuvem e retorna o texto limpo em Markdown."""
        caminho = Path(file_path)
        
        if not caminho.exists():
            print(f"[-] Erro: Arquivo PDF não encontrado no caminho {file_path}")
            return None

        print(f"[*] Enviando '{caminho.name}' para a nuvem do LlamaParse...")
        try:
            # O LlamaParse faz o upload, processa e devolve uma lista de "Documentos"
            documentos = self.parser.load_data(str(caminho))

            if not documentos:
                print("[-] Falha: LlamaParse retornou um conteúdo vazio.")
                return None

            # Concatena o texto caso o LlamaParse fragmente o retorno em múltiplas páginas
            texto_completo = "\n\n".join([doc.text for doc in documentos])
            
            print("[+] PDF processado com sucesso! Texto extraído.")
            return texto_completo

        except Exception as e:
            print(f"[-] Falha na comunicação com a API do LlamaParse: {e}")
            return None
