import json
import re
from groq import Groq

MODEL_NAME = "llama-3.3-70b-versatile"

def get_client(api_key: str) -> Groq:
    return Groq(api_key=api_key)

def _extrair_json(texto: str) -> dict:
    texto = texto.strip()

    texto = re.sub(r"^```(?:json)?", "", texto, flags=re.IGNORECASE).strip()
    texto = re.sub(r"```$", "", texto).strip()

    try:
        return json.loads(texto)
    except json.JSONDecodeError:
        inicio = texto.find("{")
        fim = texto.rfind("}")

        if inicio != -1 and fim != -1 and fim > inicio:
            trecho = texto[inicio:fim + 1]
            return json.loads(trecho)
        raise

def gerar_resumo(client: Groq, conteudo: str, nivel: str = "médio") -> str:
    prompt_sistema = (
        "Você é um assistente de estudos especializado em criar resumos "
        "claros, organizados e didáticos a partir de conteúdos enviados "
        "por estudantes. Use Markdown com títulos, tópicos e destaques "
        "para os conceitos mais importantes. Seja fiel ao conteúdo original. "
        "sem inventar informações."
    )

    prompt_usuario = f"""
Crie um resumo em nível "{nivel}" de detalhamento para o conteúdo abaixo.

Estrutura o resumo assim:
1. Um título curto para o tema
2. Uma visão geral de 2-3 linhas
3. Tópicos principais em nullet points
4. Uma seção final "Pontos-chave para memorizar" com no máximo 5 items

Conteúdo a ser resumido:
\"\"\"
{conteudo}
\"\"\"
"""
    
    resposta = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
        temperature=0.3,
        max_tokens=1500,
    )
    return resposta.choices[0].message.content


def gerar_exercicios(
        client: Groq,
        conteudo: str,
        quantidade: int = 5,
        tipo: str = "múltipla escolha",
) -> list:
    prompt_sistema = (
        "Você é um gerador de exercícios educacionais. Sempre responda "
        "APENAS com um JSON válido, sem nenhum texto adicional, sem "
        "comentários e sem markdown. O JSON deve seguir EXATAMENTE o "
        "esquema solicitado pelo usuário."
    )

    instrucao_tipo = {
        "múltipla escolha": "todas as questões devem ser de múltipla escolha com 4 alternativas (A, B, C, D)",
        "dissertativa": "todas as questões devem ser dissertativas (resposta aberta, sem alternativas)",
        "mista": "misture questões de múltipla escolha (4 alternativas) e dissertativas",
    }.get(tipo, "todas as questões devem ser de múltipla escolha com 4 alternativas (A, B, C, D)")

    prompt_usuario = f"""
Com base no conteúdo abaixo, gere exatamente {quantidade} questões de estudo.
{instrucao_tipo}.

Para questões de múltipla escolha, a "resposta_correta" deve ser o texto completo
da alternativa correta (não apenas a letra).

Para questões dissertativas, "resposta_correta" deve trazer um gabarito esperado,
descrevendo os pontos que uma boa resposta deveria conter.

Responda SOMENTE com um JSON no seguinte formato.

{{
    "questoes": [
    {{
        "pergunta": "texto da pergunta",
        "tipo": "multipla_escolha",
        "alternativas": ["...", "...", "...", "..."],
        "resposta_correta": "texto da alternativa correta"
    }},
    {{
        "pergunta": "texto da pergunta dissertativa",
        "tipo": "dissertativa",
        "alternativas": [],
        "resposta_correta": "descrição do gabarito esperado"
    }}
    ]
}}

Conteúdo de referência:
\"\"\"
{conteudo}
\"\"\"
"""
    
    resposta = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
        temperature=0.5,
        max_tokens=2000,
    )

    texto_resposta = resposta.choices[0].message.content
    dados = _extrair_json(texto_resposta)
    return dados.get("questoes", [])

def corrigir_resposta(
    client: Groq,
    pergunta: str,
    tipo_questao: str,
    resposta_correta: str,
    resposta_usuario: str,
) -> dict:
    if tipo_questao == "multipla_escolha":
        resposta_usuario_normalizada = resposta_usuario.strip().lower()
        resposta_correta_normalizada = resposta_correta.strip().lower()

        acertou = resposta_usuario_normalizada == resposta_correta_normalizada

        feedback = (
            "Resposta correta! Muito bem." 
            if acertou
            else f"Resposta incorreta. A alternativa correta era: \"{resposta_correta}\"."
        )
        return {
            "correta": acertou,
            "feedback": feedback,
            "nota": 10.0 if acertou else 0.0,
        }
    
    prompt_sistema = (
        "Você é um corretor de provas justo e construtivo. Avalie a resposta "
        "do estudante comparando com o gabarito esperado. Responda APENAS "
        "com um JSON válido, sem texto adicional."
    )

    prompt_usuario = f"""
Pergunta: {pergunta}

Gabarito esperado:
{resposta_correta}

Resposta do estudante:
\"\"\"
{resposta_usuario}
\"\"\"

Avalie a resposta do estudante e responda SOMENTE com este JSON:

{{
    "correta": true,
    "nota": 0,
    "feedback": "comentário brave, construtivo e específico sobre o que foi bem e o que poderia melhorar"
}}
"""
    
    resposta = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
        temperature=0.2,
        max_tokens=500,
    )

    texto_resposta = resposta.choices[0].message.content
    return _extrair_json(texto_resposta)