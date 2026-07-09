from agno.agent import Agent
from agno.models.openrouter import OpenRouter
from pydantic import BaseModel, Field
from typing import List, Optional, Text
import os
from dotenv import load_dotenv
from pathlib import Path

# Carrega .env do diretório raiz do projeto
load_dotenv(Path(__file__).resolve().parent.parent.parent.parent / '.env' , override=True)  


SYSTEM_PROMPT = """\
You are an expert medical taxonomist and clinical librarian. Your task is to analyze the title of a medical scientific article and categorize it into the medical specialties for which it is most highly relevant.

CRITICAL RULES:
1. Identify a maximum of 3 medical specialties that represent the primary target audience for the article. If the article is highly specific, returning 1 or 2 is perfectly acceptable.
2. Use standard, universally recognized medical specialties (e.g., Cardiologia, Oncologia, Pediatria, Psiquiatria, Medicina Interna).
3. The names of the specialties MUST be translated and output strictly in Brazilian Portuguese.
4. Do not include sub-specialties unless the article is exclusively focused on it (e.g., use "Endocrinologia" instead of "Neuroendocrinologia" unless strictly necessary).
5. Output ONLY the structured data requested, without any conversational text, explanations, or introductory phrases.

"""

class ArticleSpecialties(BaseModel):
    """Modelo para forçar o output estruturado das especialidades médicas."""
    
    especialidades: List[str] = Field(
        description="Uma lista de strings contendo no máximo 3 especialidades médicas em Português do Brasil (ex: ['Cardiologia', 'Cirurgia Geral']).",
        max_length=3,
        min_length=1
    )

class Medical_CategorizerAgent:

    def __init__(self, model_id: str = "deepseek/deepseek-v4-pro", temperature: float = 0.3):
            api_key = os.getenv("OPENROUTER_API_KEY")
            if not api_key:
                raise ValueError("OPENROUTER_API_KEY não encontrada. Verifique o arquivo .env ou a variável de ambiente.")

            self.agent = Agent(
                model=OpenRouter(
                    id=model_id, 
                    temperature=temperature, 
                    api_key=api_key,
                    ),
                instructions=SYSTEM_PROMPT,
                
                output_schema=ArticleSpecialties
                # Optional: add memory if needed across runs
                # memory=AgentMemory(),
            )

    def categorize_article(self, article_title: str) -> List[str]:
            """Recebe o título de um artigo e retorna uma lista de especialidades médicas em Português do Brasil."""
            result = self.agent.run(article_title)
            if result.content:
                return result.content.especialidades
            else:
                return result.content