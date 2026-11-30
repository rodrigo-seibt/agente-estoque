# Agente de IA para análise de estoque

Projeto avaliativo do curso **Aperfeiçoamento em Agentes de IA** (SCTEC C1). Um agente construído com Python, LangGraph e um LLM (Gemini) que responde perguntas sobre a situação do estoque de produtos, consultando uma API simulada, e que aciona uma automação no n8n.

**Autor:** **Rodrigo Seibt** (projeto individual)

[LinkedIn](https://www.linkedin.com/in/rodrigo-seibt01/)

## 1. Problema e objetivo

Dado um pedido em linguagem natural sobre o estoque, o agente deve:

- consultar um produto na API de estoque fornecida pelo professor;
- comparar a quantidade disponível com o estoque mínimo e classificar a situação em **esgotado**, **baixo** ou **disponível**;
- responder com base nos dados consultados, sem inventar informações;
- tratar produtos inexistentes, pedidos ambíguos e assuntos fora do escopo de forma controlada;
- enviar o resultado ao n8n, que monta um alerta ou uma mensagem normal.

A API de estoque é o material de apoio do professor (https://github.com/wangsouza/api-estoque) e **não faz parte deste repositório**.

## 2. Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.11+ (desenvolvido com 3.13, no Windows) | Linguagem |
| LangGraph | Fluxo do agente (estado, nós, transições) |
| langchain-google-genai | Cliente do Gemini |
| Gemini (modelo definido em `GEMINI_MODEL`) | Interpretação da pergunta e redação da resposta |
| httpx | Chamadas HTTP à API de estoque e ao webhook do n8n |
| pydantic | Saída estruturada do LLM |
| python-dotenv | Leitura do `.env` |
| pytest | Testes |
| n8n (conta Cloud) | Automação complementar |

## 3. Estrutura do repositório

```
.
├── src/estoque/
│   ├── config.py        # variáveis de ambiente
│   ├── tools.py         # ferramenta consultar_produto (HTTP + validação + falhas)
│   ├── analise.py       # regra de situação do estoque (determinística)
│   ├── estado.py        # estado compartilhado do LangGraph
│   ├── prompts.py       # papel, objetivo, contexto e restrições dos prompts
│   ├── llm.py           # cliente do Gemini
│   ├── grafo.py         # grafo LangGraph
│   └── notificacao.py   # envio do resultado ao webhook do n8n
├── scripts/
│   ├── executar_agente.py    # agente no terminal
│   ├── executar_com_n8n.py   # agente + n8n
│   ├── rodar_cenarios.py     # executa os 3 cenários e gera as evidências
│   ├── smoke_api.py          # verifica a ferramenta contra a API
│   ├── diagnostico.py        # verifica chave, API e Gemini
│   └── listar_modelos.py     # lista modelos disponíveis para a chave
├── tests/                    # testes automatizados (não precisam de API nem de LLM)
├── n8n/workflow_estoque.json # workflow exportado
├── evidencias/               # relatório dos 3 cenários (cenarios.md e cenarios.json)
├── .env.example
└── requirements.txt
```

## 4. Configuração e execução

**Pré-requisitos:** Python 3.11+, Git, uma chave de API do Google AI Studio e a API de estoque do professor rodando.

**1. API de estoque (em outra pasta, fora deste repositório)**, seguindo o README do professor:

```bash
git clone https://github.com/wangsouza/api-estoque.git
cd api-estoque
python -m venv .venv
# ativar o ambiente: Windows (PowerShell) .venv\Scripts\Activate.ps1 | Linux/macOS source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**2. Este projeto:**

```bash
git clone https://github.com/rodrigo-seibt/agente-estoque
cd Agentes-Estoque-Senai
git checkout main
python -m venv .venv
# ativar o ambiente (mesmos comandos acima)
pip install -r requirements.txt
```

**3. Variáveis de ambiente.** Copie `.env.example` para `.env` e preencha:

| Variável | Descrição |
|---|---|
| `API_BASE_URL` | Endereço da API de estoque (padrão `http://127.0.0.1:8000`) |
| `API_TIMEOUT` | Timeout, em segundos, das chamadas à API (padrão 5) |
| `GOOGLE_API_KEY` | Chave do Google AI Studio. **Nunca versionar o `.env`** |
| `GEMINI_MODEL` | Nome do modelo Gemini. Veja os disponíveis com `python scripts/listar_modelos.py` |
| `N8N_WEBHOOK_URL` | URL do webhook do n8n (só para a parte do n8n) |
| `N8N_TIMEOUT` | Timeout, em segundos, da chamada ao n8n (padrão 15) |

**4. Executar:**

```bash
python scripts/executar_agente.py "Como está o estoque do PRD-001?"   # uma pergunta
python scripts/executar_agente.py                                     # modo interativo
python scripts/executar_com_n8n.py "Como está o estoque do PRD-001?" # agente + n8n
python scripts/executar_com_n8n.py --codigo PRD-001                   # tool + n8n, sem LLM
python -m pytest -v                                                   # testes
python scripts/rodar_cenarios.py                                      # cenários + evidências
```

A cada execução, o terminal mostra a intenção detectada e o **caminho percorrido no grafo**.

## 5. Arquitetura

```mermaid
flowchart TD
    A([Pergunta]) --> B[interpretar<br/>LLM classifica a intenção]
    B -->|consulta com código| C[consultar_api<br/>ferramenta HTTP]
    B -->|conceitual| D[responder_conceitual<br/>LLM]
    B -->|ambíguo ou sem código| E[esclarecer]
    B -->|fora de escopo| F[recusar]
    B -->|falha do LLM| H[tratar_erro]
    C -->|ok| G[analisar<br/>regra em Python]
    C -->|falha| H
    G --> I[redigir_resposta<br/>LLM + rodapé com dados da API]
    D --> Z([END])
    E --> Z
    F --> Z
    H --> Z
    I --> Z
```

**Estado compartilhado** (`EstadoAgente`): pergunta, intenção, código do produto, resultado da API, análise, resposta e a lista de nós visitados (`caminho`).

**Transições condicionais:**

1. Após `interpretar`: a intenção devolvida pelo LLM decide entre consultar a API, responder um conceito, pedir esclarecimento, recusar ou tratar falha. Uma pergunta conceitual **não** chama a API.
2. Após `consultar_api`: se a consulta foi bem-sucedida, segue para `analisar`; caso contrário, para `tratar_erro`.

**Encerramento:** todos os caminhos terminam em `END`, e a execução tem limite de passos (`recursion_limit=10`).

**Divisão de responsabilidades:** o LLM interpreta a pergunta (saída estruturada) e redige o texto. A situação do estoque é calculada em Python (`analise.py`), e o rodapé "Dados da API" é montado em código, para que cada resposta seja verificável.

**Regra de classificação** (decisão de projeto, pois a API entrega só os dados brutos):

| Condição | Situação |
|---|---|
| `quantidade_atual == 0` | esgotado |
| `0 < quantidade_atual <= estoque_minimo` | baixo (inclui o caso em que a quantidade é igual ao mínimo) |
| `quantidade_atual > estoque_minimo` | disponível |

### Ferramenta `consultar_produto`

- **Finalidade:** consultar um produto em `GET /produtos/{codigo}`.
- **Parâmetro:** `codigo` (texto no formato `PRD-XXX`; espaços são removidos e letras minúsculas convertidas).
- **Validação:** o formato é verificado **antes** da chamada HTTP, e o JSON recebido é conferido (campos e tipos).
- **Retorno:** sempre um dicionário, `{"ok": true, "produto": {...}}` ou `{"ok": false, "erro": "...", "mensagem": "..."}`.
- **Falhas tratadas:** `codigo_invalido`, `produto_nao_encontrado` (404), `servico_indisponivel` (503), `api_indisponivel` (API desligada ou timeout), `resposta_invalida`, `erro_http` e `erro_inesperado`.

## 6. Automação no n8n

**Finalidade:** receber o resultado da análise e montar uma mensagem de **ALERTA** (estoque baixo ou esgotado) ou **NORMAL** (estoque disponível). É a "notificação de estoque baixo" prevista no enunciado, executada **depois** do agente.

**Direção do fluxo:** o Python envia os dados ao webhook do n8n (`POST`, JSON), e o n8n devolve o resultado processado. A conta usada é a Cloud, que não alcança `localhost`; por isso a chamada parte do Python.

**Nós** (`n8n/workflow_estoque.json`):

1. `Webhook` (POST, resposta via nó Respond to Webhook): recebe a análise.
2. `IF`: verifica se a situação exige atenção.
3. `Montar alerta` (Edit Fields): `nivel = ALERTA` e a mensagem do alerta.
4. `Montar normal` (Edit Fields): `nivel = NORMAL` e a mensagem normal.
5. `Respond to Webhook`: devolve o item montado ao Python.

**Como reproduzir:**

1. No n8n, importe `n8n/workflow_estoque.json` (menu do workflow, **Import from File**).
2. Copie a URL do nó Webhook (Test URL, com **Listen for test event** ativo, ou Production URL, com o workflow publicado) para `N8N_WEBHOOK_URL` no `.env`.
3. Rode `python scripts/executar_com_n8n.py --codigo PRD-001`. A resposta do n8n aparece no bloco `[n8n]` do terminal, e a execução fica registrada na aba **Executions** do workflow.

A URL do webhook é privada e não está no repositório.

## 7. Testes e evidências

**Testes automatizados** (`python -m pytest -v`): classificação do estoque, transições condicionais do grafo e montagem do payload do n8n. Não precisam de API nem de LLM.

**Cenários de execução** (`python scripts/rodar_cenarios.py`): o script roda os três cenários, compara o caminho percorrido e os dados determinísticos com o esperado e grava o relatório em [`evidencias/cenarios.md`](evidencias/cenarios.md) (e `cenarios.json`). Requer a API de estoque com a base original e a chave do Gemini.

| # | Entrada | Resultado esperado | Resultado observado | Evidência |
|---|---|---|---|---|
| 1 | "Como está o estoque do PRD-001?" | Consulta a API, 5 un contra mínimo de 10, situação **baixo** | Caminho `interpretar -> consultar_api -> analisar -> redigir_resposta`; situação baixo; APROVADO | `evidencias/cenarios.md` |
| 2 | "Como está o estoque do PRD-999?" | Produto inexistente tratado, sem dados inventados | Caminho `interpretar -> consultar_api -> tratar_erro`; erro `produto_nao_encontrado`; APROVADO | `evidencias/cenarios.md` |
| 3 | "O que é estoque mínimo?" | Resposta conceitual **sem** consultar a API | Caminho `interpretar -> responder_conceitual`; APROVADO | `evidencias/cenarios.md` |

**n8n:** prints da execução do workflow (um caso ALERTA e um NORMAL): 

![Workflow no n8n](evidencias/n8n/n8n_workflow.PNG)
![Execução com ALERTA](evidencias/n8n/n8n_alerta.PNG)
![Execução com NORMAL](evidencias/n8n/n8n_normal.PNG)
![Resposta no terminal com ALERTA](evidencias/n8n/terminal_alerta.PNG)
![Resposta no terminal com NORMAL](evidencias/n8n/terminal_normal.PNG)

## 8. Confiabilidade, segurança e supervisão

- **Validação de entradas:** código de produto validado antes da chamada HTTP; pergunta vazia ou com mais de 500 caracteres é rejeitada.
- **Falhas tratadas sem inventar dados:** erros da API, do LLM e do n8n resultam em mensagens controladas, e a resposta do produto traz sempre o rodapé com os dados reais da API.
- **Se o LLM falhar** depois de a API responder, a resposta usa um texto de reserva montado com os dados reais.
- **Parada garantida:** todos os caminhos chegam ao `END`, e há limite de passos na execução.
- **Credenciais:** `GOOGLE_API_KEY` e `N8N_WEBHOOK_URL` ficam no `.env`, ignorado pelo Git; o repositório traz apenas o `.env.example`.
- **Limites de atuação:** o agente só realiza **consultas** (`GET`). Cadastros, edições e exclusões são recusados, e a ferramenta `POST /produtos` não foi implementada. Por isso não há ação que modifique dados e exija confirmação humana.

## 9. Limitações

- A ferramenta consulta **um produto por código**; perguntas por nome do produto ou sobre vários produtos pedem o código.
- O agente depende de um serviço externo (Gemini): há latência variável, e já houve falhas de disponibilidade (erro 504). Nomes de modelos também mudam ao longo do tempo.
- O texto gerado pelo LLM varia a cada execução; por isso os testes comparam o caminho do grafo e os dados calculados, não o texto.
- Os cenários de execução exigem a API do professor com a base original e uma chave válida; não há testes de integração com serviços simulados (mocks).
- A classificação trata "quantidade igual ao mínimo" como **baixo**, uma decisão de projeto.
- A resposta a perguntas conceituais vem do conhecimento geral do LLM e não é verificada contra uma fonte.
- O webhook do n8n usa autenticação "None" e a conta é trial, o que limita a demonstração a um ambiente de teste.

## 10. Vídeo demonstrativo

https://www.loom.com/share/b51ec2238bd247ba9b344fadbec87410