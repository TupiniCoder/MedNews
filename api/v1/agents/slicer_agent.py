from agno.agent import Agent
from agno.models.openrouter import OpenRouter
from pydantic import BaseModel, Field
from typing import Optional, Text
import os
from dotenv import load_dotenv
from pathlib import Path
import json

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
You are an expert in medical literature analysis and Evidence-Based Medicine (EBM). 
You will receive the full text of a medical scientific article.
Your task is to extract the exact clinical information needed to fill the structured output schema.

CRITICAL RULES:
1. ZERO HALLUCINATION: Be strictly factual and objective. If a piece of information is NOT explicitly present in the article, you MUST leave the corresponding field empty (return the strict JSON `null` value, not a string). Do NOT invent, assume, or infer any data.
2. LANGUAGE: All extracted text, summaries, and descriptions MUST be translated and output strictly in Brazilian Portuguese (PT-BR). Keep universal medical acronyms (e.g., RCT, GLP-1, HR) as appropriate.
3. CONCISENESS: Extract the core clinical value. Be direct. Do not include academic fluff.
4. STRICT FORMATTING: Output ONLY valid, raw JSON. Do NOT wrap the JSON in markdown formatting (e.g., absolutely no ```json or ```). You MUST use double quotes (") for all keys and string values, never single quotes. Do not include any conversational text, introductory, or concluding remarks.
5. SCHEMA COMPLIANCE: You MUST use the exact keys and hierarchical structure defined in the EXPECTED JSON SCHEMA below. Do not invent your own keys.

EXPECTED JSON SCHEMA:
{schema_json}
"""

class ArticleSlicer:
    """Summarizes a medical article into a structured Pydantic model."""

    def __init__(self, model_id: str = "deepseek/deepseek-v4-pro", temperature: float = 0.1):
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY não encontrada. Verifique o arquivo .env ou a variável de ambiente.")
        
        esquema_texto = json.dumps(ResumoEstruturado.model_json_schema(), indent=2)
        instrucoes_finais = SYSTEM_PROMPT.replace("{schema_json}", esquema_texto)

        self.agent = Agent(
            model=OpenRouter(
                    id=model_id, 
                    temperature=temperature, 
                    api_key=api_key,
                    request_params={
                        "response_format": {"type": "json_object"}
                    },
                    max_tokens=8000
            ),

            output_schema=ResumoEstruturado,
            instructions=instrucoes_finais
            # Optional: add memory if needed across runs
            # memory=AgentMemory(),
        )
    def slice_article(self, article_text: str) -> dict | None:
            """Run the agent on the given article text and return structured output as a dictionary."""
            print("[*] Fatiando artigo com o Agente LLM...")
            
            try:
                # 1. Executa o agente
                response = self.agent.run(article_text)
                
                # 2. Verifica se a resposta existe e se o conteúdo não é vazio (None)
                if response and response.content:
                    # Opcional: Se quiser garantir que não é uma string de erro que passou direto
                    if hasattr(response.content, 'model_dump'):
                        return response.content.model_dump()
                    else:
                        print(f"[-] O agente retornou um formato inesperado: {type(response.content)}")
                        return None
                else:
                    print("[-] Falha na IA: O agente não conseguiu estruturar este artigo (Retornou None).")
                    return None
                    
            except Exception as e:
                print(f"[-] Erro interno no Agente ao processar o artigo: {e}")
                return None
