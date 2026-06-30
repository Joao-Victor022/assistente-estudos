# Assistente de Estudos
App em Streamlit que usa a Groq API para:

1. Gerar resumos de qualquer conteúdo de estudo (anotações, capítulos, textos de aula).
2. Criar exercícios automaticamente (múltipla escolha, dissertativa ou mista) a partir do conteúdo.
3. Corrigir as respostas do usuário, com nota e feedback detalhado.

## Como Executar
#### 1. Instale as dependências

```bash
pip install -r requirements.txt
```

#### 2. Obtenha uma chave da Groq API

Crie uma conta gratuita em console.groq.com e gere uma API key.

#### 3. Execute o app

```bash
streamlit run aoop.py
```
O navegador abrirá automaticamente em https://localhost:8501.

#### 4. Insira sua chave de API

Crie uma chave da Groq na barra lateral do app (campo "Chave da Groq API").

Dica: para não digitar a chave toda vez, você pode criar um arquivo .env com o conteúdo:

```bash
GROQ_API_KEY = "sua_chave_aqui"
```

## Estrutura do projeto

```text
assistente-estudos/
|-- app.py      
|-- groq_client.py
|-- requirements.txt
|-- README.md
```

## Como funciona

- Resumo: o conteúdo colado é enviado à Groq API com um prompt que pede uma resumo estrutrurado em Markdown (visão geral, tópicos, pontos-chave).
- Exercícios: op modelo é instruído a responder em JSON escrito, o que permite renderizar as questões dinamicamente na interface (múltipla escolha ou dissertativa).
- Correção:
- Para múltipla escolha, a correção é feita localmente (comparação direta), sem custo de API.
- Para dissertativa, a resposta do usuário é enviada ao modelo junto com o gabarito esperado, e a IA retorna nota (0-10), se está correta e um feedback construtivo.

## Tecnologias

- Python
- Streamlit
- Groq API(modelo llama-3.3-70b-versatile)

