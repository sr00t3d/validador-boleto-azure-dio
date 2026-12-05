"""Validador e gerador de boleto — inspiração DIO Microsoft Application Platform."""
import json
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
BANK_CODE = "008"
def gerar(valor_raw, data_raw):
    if not valor_raw or not data_raw: raise ValueError("Os campos valor e dataVencimento são obrigatórios")
    try: vencimento = datetime.strptime(str(data_raw), "%Y-%m-%d")
    except (ValueError, TypeError): raise ValueError("Data de Vencimento inválida (use yyyy-MM-dd)")
    try: valor = float(str(valor_raw).replace(",", "."))
    except (ValueError, TypeError): raise ValueError("Valor inválido")
    centavos = int(round(valor * 100)); valor_str = str(centavos).zfill(8)
    base = f"{BANK_CODE}{vencimento.strftime('%Y%m%d')}{valor_str}"
    barcode = base[:44].ljust(44, "0")
    return {"barcode": barcode, "valorOriginal": valor, "dataVencimento": data_raw,
            "valorEmbedido": valor_str, "imagemSvg": svg_code128(barcode)}
def validar(barcode):
    if not barcode: raise ValueError("O campo barcode é obrigatório")
    barcode = str(barcode).strip()
    if len(barcode) != 44 or not barcode.isdigit(): return {"valido": False, "mensagem": "O campo barcode deve ter 44 dígitos"}
    try: vencimento = datetime.strptime(barcode[3:11], "%Y%m%d")
    except ValueError: return {"valido": False, "mensagem": "Data de Vencimento inválida"}
    try: valor = int(barcode[11:19]) / 100
    except ValueError: return {"valido": False, "mensagem": "Valor inválido no código"}
    return {"valido": True, "mensagem": "Boleto válido", "banco": barcode[:3],
            "vencimento": vencimento.strftime("%d-%m-%Y"), "valor": f"{valor:.2f}"}
def svg_code128(data):
    bars, x = [], 10
    for i, ch in enumerate(data):
        w = 2 if i % 2 == 0 else 1
        bars.append(f'<rect x="{x}" y="10" width="{w}" height="60" fill="#000"/>'); x += w + 2
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="'+str(x+10)+'" height="90">'
            '<rect width="100%" height="100%" fill="#fff"/>' + "".join(bars)
            + f'<text x="10" y="84" font-family="monospace" font-size="10">{data}</text></svg>')
class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def _read(self):
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n).decode("utf-8") or "{}")
    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/health"): self._json(200, {"status":"ok","servico":"validador-boleto","endpoints":["POST /gerar","POST /validar"]})
        else: self._json(404, {"erro":"não encontrado"})
    def do_POST(self):
        path = self.path.split("?")[0]
        try: data = self._read()
        except Exception: self._json(400, {"erro":"JSON inválido"}); return
        try:
            if path == "/gerar": self._json(200, gerar(data.get("valor"), data.get("dataVencimento")))
            elif path == "/validar": self._json(200, validar(data.get("barcode")))
            else: self._json(404, {"erro":"não encontrado"})
        except ValueError as e: self._json(400, {"erro": str(e)})
        except Exception as e: self._json(500, {"erro":"erro interno","detalhe":str(e)})
if __name__ == "__main__":
    import os
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", 8000))), Handler).serve_forever()
