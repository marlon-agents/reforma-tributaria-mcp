"""Servidor MCP sobre as calculadoras oficiais da reforma tributária (Receita Federal).

Projeto independente, sem vínculo com a Receita Federal. O resultado é apoio ao
cálculo, não consultoria tributária: confira sempre com a legislação (LC 214/2025).
"""
from __future__ import annotations

from typing import Any, Literal

from mcp.server.fastmcp import FastMCP

from .client import RtcApiError, RtcClient

DISCLAIMER = ("Apoio ao cálculo com a API oficial da Receita Federal; "
              "não substitui consultoria tributária.")

mcp = FastMCP("reforma-tributaria")
_client: RtcClient | None = None


def client() -> RtcClient:
    global _client
    if _client is None:
        _client = RtcClient()
    return _client


def set_client(c: RtcClient | None) -> None:
    global _client
    _client = c


def _call(method: str, path: str, **kw) -> dict:
    try:
        res = client().request(method, path, **kw)
    except RtcApiError as e:
        return {"ok": False, "erro": str(e)}
    res["nota"] = DISCLAIMER
    return res


def _bloquear_se_inconsistente(res: dict) -> dict:
    """A API oficial responde 200 mesmo com itens em erro. Para o modelo não ler uma
    falha como resultado, qualquer item em INCONSISTENCIA_ENTRADA descarta os totais."""
    objetos = ((res.get("dados") or {}).get("objetos")) if isinstance(res.get("dados"), dict) else None
    com_erro = [o for o in (objetos or []) if o.get("estadoItem") == "INCONSISTENCIA_ENTRADA"]
    if not com_erro:
        return res
    itens = [{"item": o.get("nObj"),
              "codigos": [e.get("code") for e in o.get("erros") or []],
              "erros": o.get("erros") or []} for o in com_erro]
    codigos = [c for i in itens for c in i["codigos"] if c]
    return {"ok": False,
            "erro_codigo": codigos[0] if codigos else "INCONSISTENCIA_ENTRADA",
            "erro": "Cálculo recusado: há item(ns) em INCONSISTENCIA_ENTRADA. "
                    "Nenhum total foi devolvido. Corrija a entrada e calcule de novo.",
            "itens_com_erro": itens,
            "nota": res.get("nota", DISCLAIMER)}


@mcp.tool()
def calcular_tributos(operacao: dict[str, Any], com_observabilidade: bool = True) -> dict:
    """Calcula CBS, IBS e Imposto Seletivo de uma operação (regime geral, LC 214/2025).

    `operacao` segue o JSON da API oficial: id, versao, dhFatoGerador, municipio (IBGE),
    uf e itens[] (numero, ncm ou nbs, cst, cClassTrib, baseCalculo, quantidade, unidade,
    aliquotasNominais obrigatórias a partir de 2027).
    Com observabilidade (padrão) cada item com erro vem marcado em `estadoItem` e os
    demais são calculados. Sem observabilidade, o primeiro erro rejeita a operação (HTTP 422).
    Se algum item vier em INCONSISTENCIA_ENTRADA, a ferramenta NÃO devolve totais nem
    itens calculados: devolve `ok: false`, `erro_codigo` (código do primeiro erro, ex.:
    REG-011) e `itens_com_erro`. Corrija a entrada e calcule de novo.
    """
    path = "/observabilidade/regime-geral" if com_observabilidade else "/regime-geral"
    res = _call("POST", path, json=operacao)
    return _bloquear_se_inconsistente(res)


@mcp.tool()
def explicar_erro(codigo: str) -> dict:
    """Descreve um código de erro da calculadora (ex.: REG-011)."""
    return _call("GET", "/observabilidade/erros", params={"codigo": codigo})


@mcp.tool()
def base_calculo_unificada(
    anoFatoGerador: int,
    tipoDocumento: Literal[55, 65],
    natureza: Literal["bem", "servico"],
    vProd: float | None = None, vFrete: float | None = None, vSeg: float | None = None,
    vOutro: float | None = None, vDesc: float | None = None, vIS: float | None = None,
    vPIS: float | None = None, vCOFINS: float | None = None,
    vICMS: float | None = None, vFCP: float | None = None,
) -> dict:
    """Base de cálculo unificada da NF-e (55) / NFC-e (65): devolve baseRG, baseIS, baseSN
    e avisos de campos ignorados pela vigência do ano informado."""
    body = {k: v for k, v in locals().items() if v is not None}
    return _call("POST", "/base-calculo/base-calculo-unificada", json=body)


@mcp.tool()
def consultar_ncm(ncm: str, data: str | None = None) -> dict:
    """Consulta uma NCM nos dados abertos. `data` no formato AAAA-MM-DD."""
    return _call("GET", "/dados-abertos/ncm", params={"ncm": ncm, "data": data})


@mcp.tool()
def consultar_nbs(nbs: str, data: str | None = None) -> dict:
    """Consulta uma NBS (serviços) nos dados abertos. `data` no formato AAAA-MM-DD."""
    return _call("GET", "/dados-abertos/nbs", params={"nbs": nbs, "data": data})


@mcp.tool()
def consultar_classificacao_tributaria(c_class_trib: str, data: str | None = None) -> dict:
    """Consulta uma cClassTrib (CBS/IBS): CST, reduções e requisitos. `data` AAAA-MM-DD."""
    return _call("GET", f"/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/{c_class_trib}",
                 params={"data": data})


@mcp.tool()
def listar_situacoes_tributarias(data: str | None = None) -> dict:
    """Lista os CST de CBS/IBS vigentes na data (AAAA-MM-DD)."""
    return _call("GET", "/dados-abertos/situacoes-tributarias/cbs-ibs", params={"data": data})


@mcp.tool()
def fundamentacoes_legais(data: str | None = None) -> dict:
    """Lista as fundamentações legais (base legal) vigentes na data (AAAA-MM-DD)."""
    return _call("GET", "/dados-abertos/fundamentacoes-legais", params={"data": data})


@mcp.tool()
def aliquota_referencia(nivel: Literal["uniao", "uf", "municipio"], codigo: str | None = None,
                        data: str | None = None) -> dict:
    """Alíquota de referência: `uniao`, `uf` (codigo = código da UF, ex.: 43) ou
    `municipio` (codigo = código IBGE). Só há alíquotas cadastradas para 2026;
    de 2027 em diante a API devolve 404 e elas devem ir em `aliquotasNominais`."""
    params: dict[str, Any] = {"data": data}
    if nivel == "uf":
        params["codigoUf"] = codigo
    elif nivel == "municipio":
        params["codigoMunicipio"] = codigo
    return _call("GET", f"/dados-abertos/aliquota-{nivel}", params=params)


@mcp.tool()
def gerar_xml(resultado_calculo: dict[str, Any], tipo: str = "nfe") -> dict:
    """Gera o XML do grupo de tributação a partir da resposta de `calcular_tributos`
    feita SEM observabilidade (POST /regime-geral)."""
    return _call("POST", "/xml/generate", params={"tipo": tipo}, json=resultado_calculo)


@mcp.tool()
def validar_xml(xml: str, tipo: str = "nfe", subtipo: Literal["grupo", "nota"] = "grupo") -> dict:
    """Valida um XML (grupo de tributação ou nota) contra o XSD oficial."""
    return _call("POST", "/xml/validate", params={"tipo": tipo, "subtipo": subtipo},
                 content=xml, headers={"Content-Type": "application/xml"})


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
