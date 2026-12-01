"""API falsa que imita respostas documentadas em docs/exemplos.md da calculadora oficial.
Serve só para testar o servidor MCP sem Java 25. NÃO calcula imposto de verdade."""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs

P = "/api/calculadora"


def calc(op):
    objs = []
    for it in op.get("itens", []):
        if it.get("ncm") == "02013000":
            objs.append({"nObj": it["numero"], "estadoItem": "INCONSISTENCIA_ENTRADA",
                         "erros": [{"code": "REG-011", "title": "NCM não vinculada"}]})
        else:
            objs.append({"nObj": it["numero"], "estadoItem": "CALCULO_SIMULADO"})
    return objs


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj, ctype="application/json"):
        data = json.dumps(obj).encode() if not isinstance(obj, bytes) else obj
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == P + "/observabilidade/erros":
            self._send(200, {"codigo": q["codigo"][0], "titulo": "NCM não vinculada"})
        elif u.path == P + "/dados-abertos/ncm":
            self._send(200, {"ncm": q["ncm"][0], "descricao": "Cervejas de malte"})
        else:
            self._send(404, {"erro": "não encontrado"})

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(n)
        if u.path == P + "/observabilidade/regime-geral":
            self._send(200, {"objetos": calc(json.loads(raw))})
        elif u.path == P + "/base-calculo/base-calculo-unificada":
            self._send(200, {"baseRG": 870.0, "baseIS": 840.0, "baseSN": 1060.0, "avisos": []})
        elif u.path == P + "/xml/validate":
            self._send(200, True)
        else:
            self._send(404, {})


def serve(port=0):
    srv = HTTPServer(("127.0.0.1", port), H)
    return srv


if __name__ == "__main__":
    s = serve(8080)
    print("mock em http://127.0.0.1:8080" + P)
    s.serve_forever()
