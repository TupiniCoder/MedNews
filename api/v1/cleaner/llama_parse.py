import os
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from llama_parse import LlamaParse

# Apague a importação do nest_asyncio. Não precisamos mais dele.

class LlamaParseExtractor:
    def __init__(self):
        caminho_env = Path(__file__).resolve().parent.parent.parent.parent / '.env'
        load_dotenv(caminho_env, override=True)
        
        self.api_key = os.getenv("LLAMA_API_KEY")
        if not self.api_key:
            raise ValueError("[-] ERRO: Chave LLAMA_API_KEY não encontrada.")

    # 1. A BOLHA DE ISOLAMENTO: Uma função 100% assíncrona
    async def _aload_pdf(self, caminho_str: str):
        """Instancia o LlamaParse e baixa o PDF dentro de um laço de eventos dedicado."""
        parser = LlamaParse(
            api_key=self.api_key,
            result_type="markdown",
            verbose=False,
            language="en",
            system_prompt="""
            You are parsing a medical scientific article.
            Extract ONLY the main body text (abstract, introduction, methods, results, discussion, conclusion).
            STRICTLY IGNORE and EXCLUDE images, tables, headers, footers, and the 'References' section.
            """
        )
        # Note o uso do método aload_data (Assíncrono)
        return await parser.aload_data(caminho_str)

    def process_pdf(self, file_path: str) -> str | None:
        """Envia o PDF para a nuvem e retorna o texto limpo em Markdown."""
        caminho = Path(file_path)
        
        if not caminho.exists():
            print(f"[-] Erro: Arquivo PDF não encontrado no caminho {file_path}")
            return None

        print(f"[*] Enviando '{caminho.name}' para a nuvem do LlamaParse...")
        try:
            # 2. O PULO DO GATO: asyncio.run() cria um laço limpo, executa o trabalho e destrói o laço.
            # O próximo PDF vai ganhar um laço de eventos virgem, zerando a chance de conflito.
            documentos = asyncio.run(self._aload_pdf(str(caminho)))

            if not documentos:
                print("[-] Falha: LlamaParse retornou um conteúdo vazio.")
                return None

            texto_completo = "\n\n".join([doc.text for doc in documentos])
            print("[+] PDF processado com sucesso! Texto extraído.")
            return texto_completo

        except Exception as e:
            print(f"[-] Falha na comunicação com a API do LlamaParse: {e}")
            return None