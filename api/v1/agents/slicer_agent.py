from agno.agent import Agent
from agno.models.openrouter import OpenRouter
from pydantic import BaseModel, Field
from typing import Optional, Text
import os
from dotenv import load_dotenv
from pathlib import Path

# Carrega .env do diretório raiz do projeto
load_dotenv(Path(__file__).resolve().parent.parent.parent.parent / '.env', override=True)  

# --- Pydantic models matching criteria_resumo.json ---
class Metadados(BaseModel):
    tipo_de_estudo: Optional[str] = Field(
        None,
        description="Type of study, e.g., Randomized Clinical Trial, Meta-analysis"
    )
    fase_do_estudo: Optional[str] = Field(
        None,
        description="Study phase if applicable, e.g., Phase 3"
    )


class PopulacaoPico(BaseModel):
    condicao_clinica: Optional[str] = Field(
        None,
        description="Clinical condition or syndrome studied, e.g., Heart Failure with Reduced Ejection Fraction"
    )
    perfil_paciente: Optional[str] = Field(
        None,
        description="Key inclusion criteria, e.g., Adults >65 years with Type 2 Diabetes Mellitus"
    )
    tamanho_amostra_n: Optional[int] = Field(
        None,
        description="Sample size (number of participants)"
    )


class IntervencaoPico(BaseModel):
    farmaco_ou_procedimento: Optional[str] = Field(
        None,
        description="Name of the active drug or intervention"
    )
    posologia: Optional[str] = Field(
        None,
        description="Dose, route of administration, and frequency (Crucial for practice)"
    )
    grupo_controle: Optional[str] = Field(
        None,
        description="Comparator used, e.g., Placebo, Standard care, Enalapril"
    )


class DesfechosResultados(BaseModel):
    desfecho_primario: Optional[str] = Field(
        None,
        description="Primary endpoint the study aimed to prove"
    )
    resultado_primario: Optional[str] = Field(
        None,
        description="Actual result for the primary endpoint"
    )
    p_value: Optional[float] = Field(
        None,
        description="P-value for the primary outcome"
    )
    intervalo_de_confianca_ic: Optional[str] = Field(
        None,
        description="Confidence interval, e.g., 95% CI 0.65-0.85"
    )


class ImpactoClinico(BaseModel):
    nnt: Optional[str] = Field(
        None,
        description="Number Needed to Treat (if reported)"
    )
    efeitos_adversos_principais: Optional[str] = Field(
        None,
        description="Main adverse effects, 2-3 most common or serious"
    )
    conclusao_factual: Optional[str] = Field(
        None,
        description="One-line factual summary of the findings"
    )


class ResumoEstruturado(BaseModel):
    metadados: Metadados = Field(
        default_factory=Metadados,
        description="Metadata about the study"
    )
    populacao_pico: PopulacaoPico = Field(
        default_factory=PopulacaoPico,
        description="Patient population details"
    )
    intervencao_pico: IntervencaoPico = Field(
        default_factory=IntervencaoPico,
        description="Intervention details"
    )
    desfechos_resultados: DesfechosResultados = Field(
        default_factory=DesfechosResultados,
        description="Outcomes and results"
    )
    impacto_clinico: ImpactoClinico = Field(
        default_factory=ImpactoClinico,
        description="Clinical impact summary"
    )


# --- Agent definition ---
SYSTEM_PROMPT = """\
You are an expert in medical literature analysis. 
You will receive the full text of a medical article.
Extract the information needed to fill the structured output schema.
Be factual and concise.
If a piece of information is NOT present in the article, leave the corresponding field empty (null). 
Do NOT invent, assume, or hallucinate any data.
Return only the structured JSON output matching the provided schema. 
No extra commentary.
"""

class ArticleSlicer:
    """Summarizes a medical article into a structured Pydantic model."""

    def __init__(self, model_id: str = "deepseek/deepseek-v4-pro", temperature: float = 0.1):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY não encontrada. Verifique o arquivo .env ou a variável de ambiente.")
        
        print(f"DEBUG: OPENROUTER_API_KEY loaded: {api_key[:6]}...{api_key[-4:]}")

        self.agent = Agent(
            model=OpenRouter(
                    id=model_id, 
                    temperature=temperature, 
                    api_key=api_key,
                    ),
            output_schema=ResumoEstruturado,
            instructions=SYSTEM_PROMPT,
            api_key=api_key
            # Optional: add memory if needed across runs
            # memory=AgentMemory(),
        )

    def slice_article(self, article_text: str) -> ResumoEstruturado:
        """Run the agent on the given article text and return structured output."""
        result: ResumoEstruturado = self.agent.run(article_text)
        return result.model_dump() #Converte o objeto Pydantic para um dicionario Python.
