"""Teste opcional contra a API oficial rodando de verdade.
Rode com: RTC_BASE_URL=http://localhost:8080/api/calculadora pytest tests/test_real_api.py

ATENÇÃO: este teste fixa valores calculados pela API oficial (ex.: CBS de R$ 42,24).
Se ele ficar vermelho, em geral NÃO é bug do servidor: o governo mudou uma alíquota ou
uma tabela. Confira a mudança, atualize o valor esperado aqui e siga em frente.
É assim de propósito: queremos saber quando as tabelas oficiais mudam."""
import json, os
from pathlib import Path
import pytest
from tests.test_server import run_session

BASE = os.environ.get("RTC_BASE_URL")
pytestmark = pytest.mark.skipif(not BASE, reason="defina RTC_BASE_URL para testar contra a API real")
OP = json.loads((Path(__file__).resolve().parent.parent / "examples" / "operacao.json").read_text())


def _calcular(op):
    async def fn(s):
        return await s.call_tool("calcular_tributos", {"operacao": op})
    return json.loads(run_session(BASE, fn).content[0].text)


def test_item_com_erro_nao_devolve_totais():
    data = _calcular(OP)  # o exemplo tem um item com NCM não vinculada (REG-011)
    assert data["ok"] is False
    assert data["erro_codigo"] == "REG-011"
    assert "dados" not in data


def test_calculo_real():
    # Valor de referência: muda se o governo alterar alíquotas. Vermelho aqui = tabelas mudaram.
    ok = {**OP, "itens": [i for i in OP["itens"] if i.get("ncm") != "02013000"]}
    data = _calcular(ok)
    estados = [o["estadoItem"] for o in data["dados"]["objetos"]]
    assert estados == ["CALCULO_SIMULADO", "CALCULO_SIMULADO"]
    assert data["dados"]["total"]["tribCalc"]["IBSCBSTot"]["gCBS"]["vCBS"] == "42.24"
