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

class Metadados(BaseModel):
    tipo_de_estudo: Optional[str] = Field(
        None,
        description="Type of study, e.g., Randomized Clinical Trial, Meta-analysis, Cohort"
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
        description="Total sample size (number of participants across all groups)"
    )

class IntervencaoPico(BaseModel):
    farmaco_ou_procedimento: Optional[str] = Field(
        None,
        description="Name of the active drug, intervention or exposure"
    )
    posologia: Optional[str] = Field(
        None,
        description="Dose, route of administration, and frequency (Crucial for practice)"
    )
    grupo_controle: Optional[str] = Field(
        None,
        description="Comparator used, e.g., Placebo, Standard care, or Unexposed group"
    )

class ResultadosQualitativos(BaseModel):
    desfecho_primario: Optional[str] = Field(
        None,
        description="Primary endpoint the study aimed to prove"
    )
    resultado_primario: Optional[str] = Field(
        None,
        description="Actual textual result for the primary endpoint"
    )
    analise_de_subgrupos: Optional[str] = Field(
            None,
            description="Key differences found in subgroup analyses (e.g., subjective vs objective diagnosis, or US vs Non-US)."
        )
    

class ResultadosQuantitativos(BaseModel):  
    # ── MÉTRICAS PARA O MOTOR ESTATÍSTICO (Floats) ──
    medida_efeito: Optional[str] = Field(
        None,
        description="Measure of effect used (Extract exactly as: RR, OR, HR). Null if not applicable."
    )
    valor_efeito: Optional[float] = Field(
        None,
        description="The numerical value of the effect measure (e.g., 0.85)."
    )
    ic_inferior: Optional[float] = Field(
        None,
        description="Lower bound of the 95% Confidence Interval (e.g., 0.75)."
    )
    ic_superior: Optional[float] = Field(
        None,
        description="Upper bound of the 95% Confidence Interval (e.g., 0.95)."
    )
    p_value: Optional[float] = Field(
        None,
        description="Exact P-value for the primary outcome (e.g., 0.03). Null if stated as '<0.05' without exact number."
    )
    i2_heterogeneidade: Optional[float] = Field(
        None,
        description="I-squared (I2) heterogeneity percentage (ONLY for meta-analyses), e.g., 96.0."
    )
    
    # ── DADOS BRUTOS PARA CÁLCULO DE NNT E RRA (Ints) ──
    eventos_intervencao: Optional[int] = Field(
        None,
        description="Absolute number of patients who had the event in the intervention group."
    )
    total_intervencao: Optional[int] = Field(
        None,
        description="Total number of patients in the intervention group."
    )
    eventos_controle: Optional[int] = Field(
        None,
        description="Absolute number of patients who had the event in the control group."
    )
    total_controle: Optional[int] = Field(
        None,
        description="Total number of patients in the control group."
    )
    
    
class Desfechos(BaseModel):
    limitacoes_declaradas: Optional[str] = Field(
        None,
        description="Limitations explicitly stated by the authors (e.g., retrospective design, recall bias, high dropout)."
    )
    efeitos_adversos_principais: Optional[str] = Field(
        None,
        description="Main adverse effects, 2-3 most common or serious."
    )
    conclusao_factual: Optional[str] = Field(
        None,
        description="One-line factual summary of the findings."
    )

class ResumoEstruturado(BaseModel):
    metadados: Metadados = Field(default_factory=Metadados)
    populacao_pico: PopulacaoPico = Field(default_factory=PopulacaoPico)
    intervencao_pico: IntervencaoPico = Field(default_factory=IntervencaoPico)
    resultados_quantitativos: ResultadosQuantitativos = Field(default_factory=ResultadosQuantitativos)
    resultados_qualitativos: ResultadosQualitativos = Field(default_factory=ResultadosQualitativos)
    desfechos: Desfechos = Field(default_factory=Desfechos)


# --- Agent definition ---
SYSTEM_PROMPT = """\
You are an expert in medical literature analysis, Evidence-Based Medicine (EBM), and epidemiological data extraction. 
You will receive the full text of a medical scientific article.
Your task is to extract the exact clinical and statistical information needed to fill the structured output schema.

CRITICAL RULES:
1. ZERO HALLUCINATION: Be strictly factual. If a piece of information is NOT explicitly present, you MUST return the strict JSON `null` value. Do NOT invent, calculate, or infer any data.
2. RAW STATISTICAL DATA IS PARAMOUNT: You must actively hunt for the absolute event counts (e.g., "45 out of 500 patients in the intervention group vs 80 out of 500 in the placebo group"). These integers are critical for our external statistical engine. 
3. DECONSTRUCT CONFIDENCE INTERVALS: When you find a 95% CI (e.g., "95% CI 0.65-0.85"), you must split it and extract ONLY the numbers into their respective float keys: lower bound (0.65) and upper bound (0.85).
4. HUNT FOR FLAWS: Diligently extract the "analise_de_subgrupos" and "limitacoes_declaradas" as these will be used for critical appraisal.
5. LANGUAGE: All textual summaries MUST be translated and output strictly in Brazilian Portuguese (PT-BR). Keep universal medical abbreviations (e.g., RCT, HR, OR, RR, NNT) as appropriate.
6. STRICT FORMATTING: Output ONLY valid, raw JSON. No markdown blocks (```json), no conversational text. Use double quotes (") for all keys.

EXPECTED JSON SCHEMA:
{schema_json}
"""


class ArticleSlicer:
    """Summarizes a medical article into a structured Pydantic model."""

    def __init__(self, model_id: str = "anthropic/claude-sonnet-5", temperature: float = 0.0):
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
