"""Testes das ferramentas sem rede e sem processo filho: cliente falso grava a chamada."""
import pytest

from reforma_tributaria_mcp import server
from reforma_tributaria_mcp.client import RtcApiError


class Fake:
    def __init__(self):
        self.calls = []

    def request(self, method, path, **kw):
        self.calls.append((method, path, kw))
        return {"status": 200, "ok": True, "dados": {}}


@pytest.fixture
def fake():
    f = Fake()
    server.set_client(f)
    yield f
    server.set_client(None)


def test_calcular_com_e_sem_observabilidade(fake):
    server.calcular_tributos({"itens": []})
    server.calcular_tributos({"itens": []}, com_observabilidade=False)
    assert fake.calls[0][1] == "/observabilidade/regime-geral"
    assert fake.calls[1][1] == "/regime-geral"
    assert fake.calls[0][0] == "POST"


def test_explicar_erro(fake):
    server.explicar_erro("REG-011")
    assert fake.calls[0] == ("GET", "/observabilidade/erros", {"params": {"codigo": "REG-011"}})


def test_base_calculo_remove_campos_vazios(fake):
    server.base_calculo_unificada(2027, 55, "bem", vProd=100.0)
    body = fake.calls[0][2]["json"]
    assert body == {"anoFatoGerador": 2027, "tipoDocumento": 55, "natureza": "bem", "vProd": 100.0}


@pytest.mark.parametrize("nivel,codigo,chave", [("uf", "43", "codigoUf"), ("municipio", "4314902", "codigoMunicipio")])
def test_aliquota_referencia_usa_o_parametro_certo(fake, nivel, codigo, chave):
    server.aliquota_referencia(nivel, codigo, "2026-06-01")
    method, path, kw = fake.calls[0]
    assert path == f"/dados-abertos/aliquota-{nivel}"
    assert kw["params"][chave] == codigo


def test_aliquota_uniao_nao_manda_codigo(fake):
    server.aliquota_referencia("uniao")
    params = fake.calls[0][2]["params"]
    assert "codigoUf" not in params and "codigoMunicipio" not in params


def test_consultas_de_dados_abertos(fake):
    server.consultar_ncm("22030000", "2027-01-01")
    server.consultar_nbs("122011200")
    server.listar_situacoes_tributarias()
    server.fundamentacoes_legais("2027-01-01")
    server.consultar_classificacao_tributaria("200028")
    paths = [c[1] for c in fake.calls]
    assert paths == [
        "/dados-abertos/ncm",
        "/dados-abertos/nbs",
        "/dados-abertos/situacoes-tributarias/cbs-ibs",
        "/dados-abertos/fundamentacoes-legais",
        "/dados-abertos/classificacoes-tributarias/cbs-ibs/class-trib/200028",
    ]


def test_xml(fake):
    server.gerar_xml({"objetos": []})
    server.validar_xml("<x/>", subtipo="nota")
    assert fake.calls[0][1] == "/xml/generate"
    kw = fake.calls[1][2]
    assert fake.calls[1][1] == "/xml/validate"
    assert kw["params"]["subtipo"] == "nota" and kw["content"] == "<x/>"
    assert kw["headers"]["Content-Type"] == "application/xml"


def test_resposta_leva_aviso_de_que_nao_e_consultoria(fake):
    res = server.explicar_erro("REG-011")
    assert "consultoria" in res["nota"]


def test_erro_de_conexao_vira_resposta_e_nao_excecao():
    class Quebrado:
        def request(self, *a, **k):
            raise RtcApiError("sem conexão")
    server.set_client(Quebrado())
    try:
        res = server.explicar_erro("REG-011")
    finally:
        server.set_client(None)
    assert res == {"ok": False, "erro": "sem conexão"}


def test_todas_as_11_ferramentas_registradas():
    nomes = {t.name for t in __import__("asyncio").run(server.mcp.list_tools())}
    assert len(nomes) == 11 and {"calcular_tributos", "validar_xml", "gerar_xml"} <= nomes
