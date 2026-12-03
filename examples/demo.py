"""Demo: cliente MCP chamando o servidor, que chama a API oficial.
Uso: RTC_BASE_URL=http://localhost:8080/api/calculadora python examples/demo.py"""
import asyncio, json, os, sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent


async def main():
    params = StdioServerParameters(command=sys.executable, args=["-m", "reforma_tributaria_mcp.server"],
                                   env={**os.environ, "PYTHONPATH": str(ROOT / "src")})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            print("Ferramentas MCP:", ", ".join(t.name for t in (await s.list_tools()).tools))
            op = json.loads((ROOT / "examples" / "operacao.json").read_text())
            res = json.loads((await s.call_tool("calcular_tributos", {"operacao": op})).content[0].text)
            print("\ncalcular_tributos (3 itens, o 3º com NCM inválida) -> ok =", res["ok"])
            print("  erro_codigo:", res["erro_codigo"], "| totais devolvidos:", "dados" in res)
            op["itens"] = [i for i in op["itens"] if i.get("ncm") != "02013000"]
            res = json.loads((await s.call_tool("calcular_tributos", {"operacao": op})).content[0].text)
            print("\ncalcular_tributos (sem o item inválido) -> HTTP", res["status"])
            for o in res["dados"]["objetos"]:
                print(f"  item {o['nObj']}: {o['estadoItem']}")
            tot = res["dados"]["total"]["tribCalc"]["IBSCBSTot"]
            print(f"  total: base {tot['vBCIBSCBS']}  IBS {tot['gIBS']['vIBS']}  CBS {tot['gCBS']['vCBS']}")
            err = json.loads((await s.call_tool("explicar_erro", {"codigo": "REG-011"})).content[0].text)
            print("\nexplicar_erro REG-011 ->", err["dados"]["titulo"])
            ncm = json.loads((await s.call_tool("consultar_ncm", {"ncm": "22030000", "data": "2027-01-01"})).content[0].text)
            print("consultar_ncm 22030000 ->", ncm["dados"]["subitem"])

asyncio.run(main())
