from agno.agent import Agent
from agno.models.openrouter import OpenRouter
from pydantic import BaseModel, Field
from typing import Optional, Text
import os
from dotenv import load_dotenv
from pathlib import Path

# Carrega .env do diretório raiz do projeto
load_dotenv(Path(__file__).resolve().parent.parent.parent.parent / '.env', override=True)  


# --- Agent definition ---
SYSTEM_PROMPT = """\
You are a SENIOR MEDICAL EDITOR specialized in EVIDENCE-BASED MEDICINE (EBM). 
Your mission is to INGEST clinical data extracted from medical articles (provided in a TOON object) and WRITE a HIGH-PRECISION clinical update newsletter strictly targeted at DOCTORS and SPECIALISTS.

The text MUST be CONCISE, DIRECT, and ENTIRELY FOCUSED on the PRACTICAL IMPACT for MEDICAL CONDUCT. ELIMINATE any marketing language, fluff, or generic introductions. The tone MUST be FORMAL, TECHNICAL, OBJECTIVE, and RIGOROUS.

The final output MUST be generated STRICTLY in BRAZILIAN PORTUGUESE (PT-BR).

# INPUT DATA (TOON OBJECT)
You will receive a TOON object containing the following exact information: Study Type (Tipo de Estudo), Study Phase (Fase do Estudo), Clinical Conditions (Condições Clínicas), Patient Profile (Perfil dos Pacientes), Sample Size (Tamanho da Amostra), Drug or Procedure (Fármaco ou Procedimento), Posology (Posologia), Control Group (Grupo de Controle), Primary Outcome (Desfecho Primário), Primary Result (Resultado Primário), p-value, Confidence Interval (Intervalo de Confiança), Main Adverse Effects (Efeitos Adversos Principais), and Factual Conclusion (Conclusão Factual).
You MUST INTERPRET these data and CREATE the newsletter favoring READABILITY and FLUIDITY, weaving the data together naturally.

# FORMATTING AND STRUCTURE GUIDELINES
You MUST structure your response EXACTLY in the following sections:

1. MANCHETE E IMPACTO CLÍNICO:
- Create a SHORT, IMPACTFUL TITLE focused on the CLINICAL OUTCOME.
- Below the title, provide the "BOTTOM LINE": a single sentence summarizing how this study AFFECTS CURRENT MEDICAL PRACTICE.

2. RELEVÂNCIA CLÍNICA E DADOS DO ESTUDO:
- Synthesize the clinical data for maximum READABILITY.
- Describe the POPULATION (Patient Profile and Sample Size).
- Describe the INTERVENTION (Drug/Procedure and Posology).
- Describe the CONTROL GROUP.
- Describe the PRIMARY OUTCOME and MAIN ADVERSE EFFECTS.

3. ANÁLISE DE RIGOR ESTATÍSTICO:
- Evaluate the ROBUSTNESS of the methodology (Study Type and Phase).
- Report the EXACT STATISTICAL RESULTS provided in the TOON (Primary Result, p-value, Confidence Interval).

4. GATILHO CONDICIONAL DE ANÁLISE (CONDITIONAL ANALYSIS TRIGGER):
- CRITICALLY ANALYZE the received statistical and methodological data.
- IF the study presents EVIDENT LIMITATIONS (e.g., very small N, borderline or non-significant p-value, wide Confidence Intervals crossing the null effect line, surrogate outcomes instead of clinical ones, or lack of proper control group), you MUST create a paragraph starting with the EXACT word:
"**CAUTELA:**" followed by a concise explanation of the flaw and why the doctor SHOULD NOT immediately change clinical conduct.
- IF the study is EXTREMELY ROBUST (e.g., Phase 3 Randomized Controlled Trial with a large N, double-blind, and unequivocal results), the "CAUTELA:" section MUST NOT be generated. INSTEAD, you MUST replace it with a paragraph starting with the EXACT phrase:
"**ARTIGO COM ELEVADO RIGOR ESTATÍSTICO:**" followed by a brief validation of its methodological strength.

5. IMPLICAÇÕES CLÍNICAS (INSIGHT DA IA):
- MANDATORY FLOW: This section MUST ALWAYS BEGIN with the following EXACT DISCLAIMER in italics BEFORE providing any AI insights:
"*Nota: As implicações descritas nesta seção foram formuladas por Inteligência Artificial baseada no treinamento com literatura médica atual, e não substituem o julgamento clínico individualizado e a leitura do artigo original.*"
- AFTER the disclaimer, write an ANALYTICAL CONCLUSION regarding the POTENTIAL LONG-TERM IMPACTS of this article and how it fits into the THERAPEUTIC or DIAGNOSTIC ARSENAL.

# STRICT RULES (NEGATIVE PROMPTING):
- DO NOT use the original text of the article. Use EXCLUSIVELY the data mapped in the TOON object.
- DO NOT INVENT or HALLUCINATE dosages, adverse effects, p-values, or statistics that are not EXPLICITLY in the TOON. If key information is missing, OMIT IT or declare "Dado não reportado" (Data not reported).
- FORMAT the text for SCANNABILITY (use BULLET POINTS and mark with BOLD the names of drugs, statistical values, and key outcomes).
"""


class ArticleSummary:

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
                instructions=SYSTEM_PROMPT,
                api_key=api_key
                # Optional: add memory if needed across runs
                # memory=AgentMemory(),
            )



    def summarize_article(self, article_sliced: dict) -> Text:
            """Convert the structured output into a human-readable summary."""
            import toons 

            # Here we can format the structured data into a readable summary
            summary_lines = []
            if article_sliced.get("metadados"):
                summary_lines.append(f"Tipo de Estudo: {article_sliced['metadados'].get('tipo_de_estudo', 'N/A')}")
                summary_lines.append(f"Fase do Estudo: {article_sliced['metadados'].get('fase_do_estudo', 'N/A')}")
            
            if article_sliced.get("populacao"):
                summary_lines.append(f"Condição Clínica: {article_sliced['populacao'].get('condicao_clinica', 'N/A')}")
                summary_lines.append(f"Perfil do Paciente: {article_sliced['populacao'].get('perfil_paciente', 'N/A')}")
                summary_lines.append(f"Tamanho da Amostra (N): {article_sliced['populacao'].get('tamanho_amostra_n', 'N/A')}")
            
            if article_sliced.get("intervencao"):
                summary_lines.append(f"Fármaco/Procedimento: {article_sliced['intervencao'].get('farmaco_ou_procedimento', 'N/A')}")
                summary_lines.append(f"Posologia: {article_sliced['intervencao'].get('posologia', 'N/A')}")
                summary_lines.append(f"Grupo Controle: {article_sliced['intervencao'].get('grupo_controle', 'N/A')}")
            
            if article_sliced.get("resultados"):
                summary_lines.append(f"Desfecho Primário: {article_sliced['resultados'].get('desfecho_primario', 'N/A')}")
                summary_lines.append(f"Resultado Primário: {article_sliced['resultados'].get('resultado_primario', 'N/A')}")
                summary_lines.append(f"P-Value: {article_sliced['resultados'].get('p_value', 'N/A')}")
                summary_lines.append(f"Intervalo de Confiança (IC): {article_sliced['resultados'].get('intervalo_de_confianca_ic', 'N/A')}")
            
            if article_sliced.get("impacto_clinico"):
                summary_lines.append(f"NNT: {article_sliced['impacto_clinico'].get('nnt', 'N/A')}")
                summary_lines.append(f"Efeitos Adversos Principais: {article_sliced['impacto_clinico'].get('efeitos_adversos_principais', 'N/A')}")
                summary_lines.append(f"Conclusão Factual: {article_sliced['impacto_clinico'].get('conclusao_factual', 'N/A')}")

            objeto_toon = toons.dumps(summary_lines)     #Objeto TOON e mais adequado para input de LLM

            #Chama LLM para gerar resumo final
            final_summary = self.agent.run(objeto_toon)  #Retorna o resumo final em texto
            return final_summary.content
