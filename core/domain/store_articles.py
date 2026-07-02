"""
1) RECEBE ARTIGOS DO DOAJ E OPENALEX
2) ENVIA ESSES ARTIGOS PARA LLM REALIZAR A SÍNTESE E RESUMO
3) SALVA O RESUMO NO BANCO DE DADOS
"""

import re
import pdfplumber
from typing import Dict, List, Optional, Tuple


def extract_sections_from_pdf(pdf_path: str) -> Dict[str, str]:
    """
    Extrai o texto de um artigo médico em PDF e separa em seções (Abstract, Introduction, Methods, etc.).
    Retorna um dicionário com chaves canônicas e o texto de cada seção.
    """
    # Mapeamento de padrões de cabeçalho (regex) para chave canônica
    SECTION_PATTERNS: List[Tuple[str, str]] = [
        (r'(?i)^\s*(?:abstract|resumo)\s*:?\s*$', 'abstract'),
        (r'(?i)^\s*(?:introduction|introdução|background)\s*:?\s*$', 'introduction'),
        (r'(?i)^\s*(?:methods?|materials?\s*(?:and|&)\s*methods?|methodology|métodos?|metodologia)\s*:?\s*$', 'methods'),
        (r'(?i)^\s*(?:results?|findings|resultados?|achados)\s*:?\s*$', 'results'),
        (r'(?i)^\s*(?:discussion|discussão)\s*:?\s*$', 'discussion'),
        (r'(?i)^\s*(?:conclusion|conclusão|summary|concluding\s*remarks)\s*:?\s*$', 'conclusion'),
        (r'(?i)^\s*(?:references|bibliography|referências|bibliografia)\s*:?\s*$', 'references'),
        # Padrões com numeração (ex.: "1. Introduction", "2. Methods")
        (r'(?i)^\s*\d+[\.\)]\s*(?:introduction|introdução|background)\s*:?\s*$', 'introduction'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:methods?|materials?\s*(?:and|&)\s*methods?|methodology|métodos?|metodologia)\s*:?\s*$', 'methods'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:results?|findings|resultados?|achados)\s*:?\s*$', 'results'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:discussion|discussão)\s*:?\s*$', 'discussion'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:conclusion|conclusão|summary|concluding\s*remarks)\s*:?\s*$', 'conclusion'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:references|bibliography|referências|bibliografia)\s*:?\s*$', 'references'),
    ]

    # Extrair texto completo do PDF
    full_text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text()
            if page_text:
                full_text += page_text + "\n"

    # Limpeza básica: remover cabeçalhos/rodapés comuns (números de página, DOI, etc.)
    full_text = re.sub(r'\n\s*\d+\s*\n', '\n', full_text)  # número de página isolado
    full_text = re.sub(r'(?i)doi:\s*\S+', '', full_text)
    full_text = re.sub(r'\n\s*www\.\S+', '', full_text)

    # Dividir em linhas para análise
    lines = full_text.split('\n')
    sections: Dict[str, List[str]] = {}
    current_section = 'preamble'  # texto antes do primeiro cabeçalho
    sections[current_section] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        # Verificar se a linha é um cabeçalho conhecido
        matched_section = None
        for pattern, canonical in SECTION_PATTERNS:
            if re.match(pattern, stripped):
                matched_section = canonical
                break

        if matched_section:
            current_section = matched_section
            if current_section not in sections:
                sections[current_section] = []
            # Não adicionar a linha do cabeçalho ao conteúdo
            continue

        # Adicionar linha à seção atual
        sections[current_section].append(line)

    # Juntar linhas de cada seção e limpar espaços extras
    result = {}
    for sec, content_lines in sections.items():
        if sec == 'preamble':
            continue  # ignorar texto antes do primeiro cabeçalho (ex.: título, autores)
        text = '\n'.join(content_lines).strip()
        text = re.sub(r'\n{3,}', '\n\n', text)  # normalizar múltiplas quebras
        if text:
            result[sec] = text

    # Se nenhuma seção foi identificada, retornar o texto completo como fallback
    if not result:
        result['full_text'] = full_text.strip()

    return result
