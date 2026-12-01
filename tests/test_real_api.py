"""Teste opcional contra a API oficial rodando de verdade.
Rode com: RTC_BASE_URL=http://localhost:8080/api/calculadora pytest tests/test_real_api.py"""
import json, os
from pathlib import Path
import pytest
from tests.test_server import run_session

BASE = os.environ.get("RTC_BASE_URL")
pytestmark = pytest.mark.skipif(not BASE, reason="defina RTC_BASE_URL para testar contra a API real")


def test_calculo_real():
    op = json.loads((Path(__file__).resolve().parent.parent / "examples" / "operacao.json").read_text())

    async def fn(s):
        return await s.call_tool("calcular_tributos", {"operacao": op})
    data = json.loads(run_session(BASE, fn).content[0].text)
    estados = [o["estadoItem"] for o in data["dados"]["objetos"]]
    assert estados == ["CALCULO_SIMULADO", "CALCULO_SIMULADO", "INCONSISTENCIA_ENTRADA"]
    assert data["dados"]["total"]["tribCalc"]["IBSCBSTot"]["gCBS"]["vCBS"] == "42.24"
