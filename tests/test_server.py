"""Teste ponta a ponta: cliente MCP (stdio) -> servidor MCP -> API falsa."""
import asyncio, json, os, sys, threading
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from tests.mock_api import serve

ROOT = Path(__file__).resolve().parent.parent


def run_session(base_url, fn):
    env = {**os.environ, "RTC_BASE_URL": base_url, "PYTHONPATH": str(ROOT / "src")}
    params = StdioServerParameters(command=sys.executable, args=["-m", "reforma_tributaria_mcp.server"], env=env)

    async def go():
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                return await fn(s)
    return asyncio.run(go())


def test_end_to_end():
    srv = serve(0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}/api/calculadora"
    op = json.loads((ROOT / "examples" / "operacao.json").read_text())

    async def fn(s):
        tools = [t.name for t in (await s.list_tools()).tools]
        calc = await s.call_tool("calcular_tributos", {"operacao": op})
        err = await s.call_tool("explicar_erro", {"codigo": "REG-011"})
        return tools, calc, err

    tools, calc, err = run_session(base, fn)
    assert "calcular_tributos" in tools and "validar_xml" in tools and len(tools) == 11
    data = json.loads(calc.content[0].text)
    # item 3 está em INCONSISTENCIA_ENTRADA: sem totais, código de erro num único campo
    assert data["ok"] is False and data["erro_codigo"] == "REG-011"
    assert "dados" not in data and data["itens_com_erro"][0]["item"] == 3
    assert "REG-011" in err.content[0].text


def test_api_fora_do_ar():
    async def fn(s):
        return await s.call_tool("explicar_erro", {"codigo": "REG-011"})
    res = run_session("http://127.0.0.1:9/api/calculadora", fn)
    assert "RTC_BASE_URL" in res.content[0].text
