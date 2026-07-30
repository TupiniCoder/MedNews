from pydantic import BaseModel
from typing import Optional, List, Dict
import math

class DadosEstatisticos(BaseModel):
    tipo_estudo: str
    n_pacientes: int
    medida_efeito: str 
    valor_efeito: float
    ic_inferior: float
    ic_superior: float
    p_value: Optional[float] = None
    i2_heterogeneidade: Optional[float] = None 
    eventos_intervencao: Optional[int] = None
    total_intervencao: Optional[int] = None
    eventos_controle: Optional[int] = None
    total_controle: Optional[int] = None

class StatisticalEngine:
    """
    Avaliador determinístico de EBM.
    Valida a matemática antes do LLM emitir opinião.
    """

    def analisar(self, dados: DadosEstatisticos) -> Dict[str, any]:
        alertas = []
        status_validade = "VALIDO"
        

        # 1. Regra do Número de Pacientes (Poder Estatístico)
        if dados.n_pacientes < 50:
            alertas.append("⚠️ AMOSTRA INSUFICIENTE: O N é muito baixo para conclusões generalizáveis (Risco de Erro Tipo II).")
            status_validade = "ALERTA_CRITICO"

        # 2. Regra de Ouro do Intervalo de Confiança (Cruzamento do 1)
        if dados.medida_efeito in ["RR", "OR", "HR"]:
            if dados.ic_inferior <= 1.0 <= dados.ic_superior:
                alertas.append("🔴 RESULTADO NULO: O Intervalo de Confiança cruza a linha de nulidade (1.0). O resultado NÃO tem significância estatística, independentemente do p-valor.")
                status_validade = "INVALIDO"
            elif dados.ic_superior - dados.ic_inferior > 2.0:
                alertas.append("⚠️ PRECISÃO BAIXA: O Intervalo de Confiança é excessivamente amplo, indicando alta incerteza na estimativa real do efeito.")

        # 3. Regra de Heterogeneidade (Apenas para Meta-análises)
        if dados.i2_heterogeneidade is not None:
            if dados.i2_heterogeneidade > 75.0:
                alertas.append("🔴 HETEROGENEIDADE GRAVE: I² > 75%. Mistura de estudos muito incompatíveis. A média matemática (efeito combinado) não é confiável.")
                status_validade = "INVALIDO"
            elif dados.i2_heterogeneidade > 50.0:
                alertas.append("⚠️ HETEROGENEIDADE MODERADA: Resultados devem ser interpretados com cautela.")

        # 4. Regra do p-valor (Opcional, pois o IC já dita a regra principal)
        if dados.p_value is not None and dados.p_value >= 0.05:
             if dados.ic_inferior > 1.0 or dados.ic_superior < 1.0:
                 alertas.append("🔴 PARADOXO ESTATÍSTICO: O IC indica significância, mas o p-valor é >= 0.05. Possível erro de extração ou no estudo original.")

        impacto_clinico = self.calcular_impacto_clinico(dados)

        resultado = {
            "status": status_validade,
            "alertas_gerados": alertas,
            "impacto_clinico": impacto_clinico
        }
        
        return resultado

    @staticmethod
    def calcular_impacto_clinico(dados: DadosEstatisticos) -> Dict[str, any]:
        """
        Calcula RRA, RRR e NNT/NNH baseado nos eventos brutos do estudo.
        """
        # Verifica se o Slicer Agent conseguiu extrair os 4 números brutos
        if not all(v is not None for v in [dados.eventos_intervencao, dados.total_intervencao, dados.eventos_controle, dados.total_controle]):
            return {"erro": "Dados brutos insuficientes para cálculo de risco absoluto."}

        # 1. Calcular as Taxas de Evento
        # EER (Experimental Event Rate) / CER (Control Event Rate)
        try:
            eer = dados.eventos_intervencao / dados.total_intervencao
            cer = dados.eventos_controle / dados.total_controle
        except ZeroDivisionError:
            return {"erro": "Número total de pacientes em um dos grupos é zero."}

        if cer == 0:
            return {"erro": "Nenhum evento no grupo controle (CER=0). Impossível calcular RRR e NNT."}

        # 2. Calcular Redução do Risco Absoluto (RRA)
        # RRA = Risco no Controle - Risco na Intervenção
        rra = cer - eer
        
        impacto_clinico = {
            "risco_controle_cer_pct": round(cer * 100, 2),
            "risco_intervencao_eer_pct": round(eer * 100, 2),
        }

        # 3. Descobrir se a droga protegeu ou causou dano
        if rra > 0:
            # INTERVENÇÃO BENÉFICA (Reduziu o risco)
            rrr = rra / cer
            # Regra MBE: NNT sempre arredondado para CIMA (math.ceil), 
            # pois você não pode tratar "3.4" pacientes. Você trata 4.
            nnt = math.ceil(1 / rra) 
            
            impacto_clinico.update({
                "conclusao_clinica": "BENEFICIO",
                "RRA_pct": round(rra * 100, 2),
                "RRR_pct": round(rrr * 100, 2),
                "NNT": nnt,
                "interpretacao_pratica": f"É necessário tratar {nnt} pacientes para evitar 1 desfecho."
            })
            
        elif rra < 0:
            # INTERVENÇÃO DANOSA (Aumentou o risco - ex: Efeitos Colaterais)
            # RRA vira Aumento de Risco Absoluto (ARA)
            ara = abs(rra)
            # NNT vira Número Necessário para Causar Dano (NNH)
            nnh = math.ceil(1 / ara)
            
            impacto_clinico.update({
                "conclusao_clinica": "DANO",
                "ARA_pct": round(ara * 100, 2),
                "NNH": nnh,
                "interpretacao_pratica": f"A cada {nnh} pacientes tratados, 1 sofrerá o evento adverso (DANO)."
            })
            
        else:
            # rra == 0
            impacto_clinico.update({
                "conclusao_clinica": "NEUTRO",
                "RRA_pct": 0,
                "RRR_pct": 0,
                "NNT": "Inexistente",
                "interpretacao_pratica": "A intervenção não alterou o risco basal."
            })

        return impacto_clinico