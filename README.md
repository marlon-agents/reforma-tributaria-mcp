# reforma-tributaria-mcp

**Servidor MCP (Model Context Protocol) em Python para a Reforma Tributária do Consumo.**
Dá a agentes de IA (Claude, Cursor, Copilot, agentes próprios) acesso às calculadoras abertas da
**Receita Federal** para **CBS, IBS e Imposto Seletivo (IS)**, conforme a **LC 214/2025**, em vez de
deixar o modelo "chutar" imposto.

> Projeto independente, sem vínculo com a Receita Federal. É apoio ao cálculo, **não é consultoria tributária**:
> confira sempre com a legislação e com um contador.

Palavras-chave: Receita Federal, reforma tributária, CBS, IBS, Imposto Seletivo, LC 214/2025, NF-e, NFC-e, NFS-e,
DANFSe, NCM, NBS, cClassTrib, Simples Nacional, MCP, agentes de IA, Python.

## Prévia

[![Prévia da landing page](docs/1-landing.png)](https://marlonferreira1800-hue.github.io/reforma-tributaria-mcp/)

## Como funciona

```
Agente de IA (Claude, Cursor...)  <--MCP-->  reforma-tributaria-mcp  <--HTTP-->  API calculadora-rtc-regime-regular
```

O servidor traduz cada endpoint da API oficial em uma ferramenta MCP com descrição em português.
A API oficial é publicada pela Receita Federal em
[ReceitaFederal/calculadora-rtc-regime-regular](https://github.com/ReceitaFederal/calculadora-rtc-regime-regular)
(licença MIT) e roda localmente (Java 25).

## Rodando de verdade

Saída do `examples/demo.py` contra a API oficial da Receita rodando localmente:

![Saída do demo contra a API oficial](docs/1-proof-mcp.png)

## Ferramentas

| Ferramenta | O que faz | Endpoint da API |
|---|---|---|
| `calcular_tributos` | Calcula CBS, IBS e IS de uma operação, com erro por item | `POST /observabilidade/regime-geral`, `POST /regime-geral` |
| `explicar_erro` | Explica um código de erro (ex.: `REG-011`) | `GET /observabilidade/erros` |
| `base_calculo_unificada` | Base unificada da NF-e/NFC-e (baseRG, baseIS, baseSN) | `POST /base-calculo/base-calculo-unificada` |
| `consultar_ncm` / `consultar_nbs` | Consulta NCM e NBS | `GET /dados-abertos/ncm`, `/nbs` |
| `consultar_classificacao_tributaria` | cClassTrib: CST, reduções, requisitos | `GET /dados-abertos/classificacoes-tributarias/...` |
| `listar_situacoes_tributarias` | CST de CBS/IBS vigentes | `GET /dados-abertos/situacoes-tributarias/cbs-ibs` |
| `fundamentacoes_legais` | Base legal vigente | `GET /dados-abertos/fundamentacoes-legais` |
| `aliquota_referencia` | Alíquotas de União, UF e município (só 2026) | `GET /dados-abertos/aliquota-*` |
| `gerar_xml` / `validar_xml` | XML do grupo de tributação e validação contra o XSD | `POST /xml/generate`, `/xml/validate` |

Ainda não cobertos: Simples Nacional ([calculadora-rtc-simples-nacional](https://github.com/ReceitaFederal/calculadora-rtc-simples-nacional))
e gerador de DANFSe ([calculadora-rtc-gerador-danfse](https://github.com/ReceitaFederal/calculadora-rtc-gerador-danfse)). Estão no [roteiro](ROADMAP.md).

## Instalação

1. Suba a API oficial (Java 25), seguindo o README dela:

```bash
git clone https://github.com/ReceitaFederal/calculadora-rtc-regime-regular.git
cd calculadora-rtc-regime-regular
mkdir -p calculadora/db
./mvnw flyway:migrate -Dflyway.configFiles=./flyway/flyway-pro.conf --batch-mode
./mvnw clean package
java -Dspring.profiles.active=offline -jar target/api-regime-geral.jar
```

2. Instale e rode este servidor:

```bash
git clone https://github.com/marlonferreira1800-hue/reforma-tributaria-mcp.git
cd reforma-tributaria-mcp
pip install -e .
export RTC_BASE_URL=http://localhost:8080/api/calculadora   # padrão
reforma-tributaria-mcp
```

3. Configure no cliente MCP (exemplo Claude Desktop / Cursor):

```json
{
  "mcpServers": {
    "reforma-tributaria": {
      "command": "reforma-tributaria-mcp",
      "env": { "RTC_BASE_URL": "http://localhost:8080/api/calculadora" }
    }
  }
}
```

### Com Docker

```bash
docker build -t reforma-tributaria-mcp .
docker run -i --rm -e RTC_BASE_URL=http://host.docker.internal:8080/api/calculadora reforma-tributaria-mcp
```

O servidor fala MCP por stdio, por isso o `-i`. Dentro do container `localhost` é o próprio container: aponte `RTC_BASE_URL` para o host ou para outro container com a API oficial.

## Exemplo

`python examples/demo.py` envia uma operação com 3 itens (arroz da cesta básica, serviço de educação e um item
com NCM inválida de propósito) e imprime:

```
calcular_tributos (3 itens, o 3º com NCM inválida) -> ok = False
  erro_codigo: REG-011 | totais devolvidos: False

calcular_tributos (sem o item inválido) -> HTTP 200
  item 1: CALCULO_SIMULADO
  item 2: CALCULO_SIMULADO
  total: ...
explicar_erro REG-011 -> NCM não vinculada
```

## Testes

```bash
pip install -e ".[dev]"
pytest                                   # 13 testes com API falsa (tests/mock_api.py), sem Java
RTC_BASE_URL=http://localhost:8080/api/calculadora pytest tests/test_real_api.py   # contra a API real
```

O teste contra a API real confere os valores do exemplo da documentação oficial (CBS de R$ 42,24 no item de educação).

## Limites

- A API oficial devolve HTTP 200 mesmo com itens em erro. Por isso `calcular_tributos` não devolve totais se algum item estiver em `INCONSISTENCIA_ENTRADA`: responde `ok: false`, `erro_codigo` (ex.: `REG-011`) e `itens_com_erro`.
- Alíquotas de referência só existem para 2026; de 2027 em diante informe `aliquotasNominais`.
- Valores de 2027 em diante saem como `CALCULO_SIMULADO`.

## Para agentes

[`llms.txt`](llms.txt) resume o projeto em texto puro para modelos de linguagem.

## Licença

MIT. A API da Receita Federal tem licença própria (MIT) no repositório dela.
