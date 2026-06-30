import os
import streamlit as st
from dotenv import load_dotenv
from groq_client import get_client, gerar_resumo, gerar_exercicios, corrigir_resposta

load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

st.set_page_config(
    page_title="Assistente de Estudos",
    page_icon="📚",
    layout="wide",
)

def inicializar_estado():
    defaults = {
        "conteudo_original": "",
        "resumo": "",
        "questoes": [],
        "respostas_usuario": {},
        "correcoes": {},
        "exercicios_gerados": False,
    }
    for chave, valor in defaults.items():
        if chave not in st.session_state:
            st.session_state[chave] = valor

inicializar_estado()

with st.sidebar:
    st.header("Configurações")

    st.divider()
    st.subheader("Resumo")
    nivel_resumo = st.selectbox(
        "Nível de detalhe",
        ["básico", "médio", "avançado"],
        index=1
    )

    st.divider()
    st.subheader("Exercícios")
    qtd_exercicios = st.slider("Quantidade de questões", min_value=1, max_value=10, value=5)
    tipo_exercicios = st.selectbox(
        "Tipo de questão",
        ["múltipla escolha", "dissertativa", "mista"],
    )

    st.divider()
    if st.button("Limpar tudo", use_container_width=True):
        for chave in list(st.session_state.keys()):
            del st.session_state[chave]
        st.rerun()


st.title("Assistentes de Estudos")
st.caption("Cole seu conteúdo de estudo, gere um resumo, crie exercícios e receba correção automática.")

if not api_key:
    st.info(
        "Insira sua **chave da Groq API** na barra lateral para começar. "
        "Você pode obter uma gratuitamente em https://console.groq.com/keys",
    )


# --------------------------------
# ETAPA 1: Entrada do conteúdo
st.header("Conteúdo de estudo")

conteudo = st.text_area(
    "Cole aqui o material que você quer estudar (texto de aula, anotações, capítulo de livro, etc.)",
    height=220,
    value=st.session_state.conteudo_original,
    placeholder="Cole seu conteúdo aqui...",
)

col1, col2 = st.columns([1, 1])

with col1:
    gerar_resumo_btn = st.button("Gerar resumo", type="primary", use_container_width=True, disabled=not api_key)

with col2:
    gerar_exercicios_btn = st.button("Gerar exercícios", use_container_width=False, disabled=not api_key)


# Gerar resumo
if gerar_resumo_btn:
    if not conteudo.strip():
        st.warning("Cole algum conteúdo antes de gerar o resumo.")
    else:
        st.session_state.conteudo_original = conteudo
        with st.spinner("Gerando resumo..."):
            try:
                client = get_client(api_key)
                st.session_state.resumo = gerar_resumo(client, conteudo, nivel=nivel_resumo)
            except Exception as e:
                st.error(f"Erro ao gerar resumo: {e}")


# Gerar exercícios
if gerar_exercicios_btn:
    if not conteudo.strip():
        st.warning("Cole algum conteúdo antes de gerar exercícios.")
    else:
        st.session_state.conteudo_original = conteudo
        with st.spinner("Gerando exercícios..."):
            try:
                client = get_client(api_key)
                st.session_state.questoes = gerar_exercicios(
                    client, conteudo, quantidade=qtd_exercicios, tipo=tipo_exercicios
                )
                st.session_state.respostas_usuario = {}
                st.session_state.correcoes = {}
                st.session_state.exercicios_gerados = True
            except Exception as e:
                st.error(f"Erro ao gerar exercícios: {e}")


# --------------------------------
# ETAPA 2: Exibição do resumo
if st.session_state.resumo:
    st.header("Resumo gerado")
    with st.container(border=True):
        st.markdown(st.session_state.resumo)


 # --------------------------------
 # ETAPA 3: Exercícios e correção
if st.session_state.exercicios_gerados and st.session_state.questoes:
    st.header("Exercícios")

    with st.form("form_exercicios"):
        for i, questao in enumerate(st.session_state.questoes):
            st.subheader(f"Questão {i + 1}")
            st.write(questao.get("pergunta", ""))

            if questao.get("tipo") == "multipla_escolha":
                alternativas = questao.get("alternativas", [])
                resposta = st.radio(
                    "Escolha uma alternativa:",
                    alternativas,
                    key=f"resposta_{i}",
                    index=None,
                )
            else:
                resposta = st.text_area(
                    "Sua resposta:",
                    key=f"resposta_{i}",
                    height=100,
                )

            st.session_state.respostas_usuario[i] = resposta
            st.divider()

        corrigir_btn = st.form_submit_button("Corrigir respostas", type="primary", disabled=not api_key)

    if corrigir_btn:
        respostas_vazias = [
            i for i, r in st.session_state.respostas_usuario.items()
            if not r or not str(r).strip()
        ]
        if respostas_vazias:
            st.warning("Responda todas as questões antes de corrigir.")
        else:
            with st.spinner("Corringindo respostas..."):
                try:
                    client = get_client(api_key)
                    for i, questao in enumerate(st.session_state.questoes):
                        correcao = corrigir_resposta(
                            client,
                            pergunta=questao.get("pergunta", ""),
                            tipo_questao=questao.get("tipo", "multipla_escolha"),
                            resposta_correta=questao.get("resposta_correta", ""),
                            resposta_usuario=str(st.session_state.respostas_usuario.get(i, "")),
                        )
                        st.session_state.correcoes[i] = correcao
                except Exception as e:
                    st.error(f"Erro ao corrigir respostas: {e}")

    if st.session_state.correcoes:
        st.header("Resultado da correção")

        notas = [c.get("nota", 0) for c in st.session_state.correcoes.values()]
        media = sum(notas) / len(notas) if notas else 0
        acertos = sum(1 for c in st.session_state.correcoes.values() if c.get("correta"))

        col_a, col_b = st.columns(2)
        col_a.metric("Acertos", f"{acertos}/{len(st.session_state.questoes)}")
        col_b.metric("Nota média", f"{media:.1f} / 10")

        for i, questao in enumerate(st.session_state.questoes):
            correcao = st.session_state.correcoes.get(i)
            if not correcao:
                continue

            icone = "✅" if correcao.get("correta") else "❌"
            with st.expander(f"{icone} Questão {i + 1} - {questao.get('pergunta', '')[:60]}..."):
                st.write(f"**Sua resposta:** {st.session_state.respostas_usuario.get(i, '')}")
                st.write(f"**Feedback:** {correcao.get('feedback', '')}")
                st.write(f"**Nota:** {correcao.get('nota', 0)}/10")

