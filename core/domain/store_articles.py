import re
import fitz  # PyMuPDF
from typing import Dict, List, Tuple
import re
import fitz  # PyMuPDF
from typing import Dict, List, Tuple

import re
import fitz  # PyMuPDF
from typing import Dict, List, Tuple


def extract_sections_from_pdf(pdf_path: str) -> Dict[str, str]:
    """
    Extrai 100% do texto respeitando colunas, sem amputar margens.
    O ruído de paginação é limpo via Regex pós-extração.
    """
    SECTION_PATTERNS: List[Tuple[str, str]] = [
        (r'(?i)^\s*(?:abstract|resumo)\s*:?\s*$', 'abstract'),
        (r'(?i)^\s*(?:introduction|introdução|background)\s*:?\s*$', 'introduction'),
        (r'(?i)^\s*(?:methods?|materials?\s*(?:and|&)\s*methods?|methodology|métodos?|metodologia)\s*:?\s*$', 'methods'),
        (r'(?i)^\s*(?:results?|findings|resultados?|achados)\s*:?\s*$', 'results'),
        (r'(?i)^\s*(?:discussion|discussão)\s*:?\s*$', 'discussion'),
        (r'(?i)^\s*(?:conclusion|conclusão|summary|concluding\s*remarks)\s*:?\s*$', 'conclusion'),
        (r'(?i)^\s*(?:references|bibliography|referências|bibliografia)\s*:?\s*$', 'references'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:introduction|introdução|background)\s*:?\s*$', 'introduction'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:methods?|materials?\s*(?:and|&)\s*methods?|methodology|métodos?|metodologia)\s*:?\s*$', 'methods'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:results?|findings|resultados?|achados)\s*:?\s*$', 'results'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:discussion|discussão)\s*:?\s*$', 'discussion'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:conclusion|conclusão|summary|concluding\s*remarks)\s*:?\s*$', 'conclusion'),
        (r'(?i)^\s*\d+[\.\)]\s*(?:references|bibliography|referências|bibliografia)\s*:?\s*$', 'references'),
    ]

    full_text = ""
    
    try:
        doc = fitz.open(pdf_path)
        for page in doc:
            page_rect = page.rect
            page_width = page_rect.width
            mid_page = page_width / 2     # Calcula o centro exato da página

            blocks = page.get_text("blocks")
            valid_blocks = []
            
            for b in blocks:
                # b = (x0, y0, x1, y1, texto, block_no, block_type)
                if b[6] != 0: # Ignora imagens genéricas e gráficos
                    continue
                valid_blocks.append(b)

            # Ordena primeiro pela coluna (esquerda vs direita) e depois pela altura (y0)
            valid_blocks.sort(key=lambda b: (0 if b[0] < mid_page else 1, b[1]))
            
            for b in valid_blocks:
                full_text += b[4] + "\n"
                
        doc.close()
    except Exception as e:
        print(f"Erro ao ler o PDF: {e}")
        return {}

    # ==========================================
    # LIMPEZA DE RUÍDO (REGEX)
    # ==========================================
    # Remove números de página isolados em uma linha
    full_text = re.sub(r'\n\s*\d+\s*\n', '\n', full_text)
    # Remove DOIs
    full_text = re.sub(r'(?i)doi:\s*\S+', '', full_text)
    # Remove URLs e sites comuns em rodapés (ex: frontiersin.org)
    full_text = re.sub(r'\n\s*(?:www\.)?\S+\.(?:com|org|net|edu)\s*\n', '\n', full_text)
    # Remove cabeçalhos de autores (ex: Shen et al)
    full_text = re.sub(r'\n\s*[A-Z][a-z]+ et al\.?\s*\n', '\n', full_text)

    # ==========================================
    # PARSER DE SEÇÕES
    # ==========================================
    lines = full_text.split('\n')
    sections: Dict[str, List[str]] = {}
    current_section = 'preamble'
    sections[current_section] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        matched_section = None
        for pattern, canonical in SECTION_PATTERNS:
            if re.match(pattern, stripped):
                matched_section = canonical
                break

        if matched_section:
            current_section = matched_section
            if current_section not in sections:
                sections[current_section] = []
            continue

        sections[current_section].append(line)

    result = {}
    for sec, content_lines in sections.items():
        if sec == 'preamble':
            continue 
            
        text = '\n'.join(content_lines).strip()
        text = re.sub(r'\n{2,}', '\n', text)
        if text:
            result[sec] = text

    if not result:
        result['full_text'] = full_text.strip()

    return result

pdf_path = r"C:\Users\Daniel\MedNews\MedNews\artigos_medicos\W4392353344.pdf"

sections = extract_sections_from_pdf(pdf_path)

with open("debug_saida.txt", "w", encoding="utf-8") as f:
    f.write(sections['introduction'])  # Escreve apenas os primeiros 1000 caracteres

  # Exemplo de acesso à seção "introduction"