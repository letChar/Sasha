"""Локальный эмулятор REST API 1С:CRM для воспроизводимой демонстрации."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json

DEALS = []


class Handler(BaseHTTPRequestHandler):
    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.send_json({"crm": "1С:CRM mock", "deals": DEALS})

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(size) or b"{}")
        method = self.path.rsplit("/", 1)[-1].replace(".json", "")
        fields = payload.get("fields", {})
        if method == "crm.deal.list":
            invoice = payload.get("filter", {}).get("UF_INVOICE_ID")
            self.send_json({"result": [d for d in DEALS if d.get("UF_INVOICE_ID") == invoice]})
        elif method == "crm.deal.add":
            deal = {"ID": len(DEALS) + 1, **fields}
            DEALS.append(deal)
            self.send_json({"result": deal["ID"]}, 201)
        elif method == "crm.deal.update":
            deal = next(d for d in DEALS if d["ID"] == payload["id"])
            deal.update(fields)
            self.send_json({"result": deal["ID"]})
        else:
            self.send_json({"error": "unknown_method"}, 404)


if __name__ == "__main__":
    print("Эмулятор 1С:CRM: http://127.0.0.1:8080")
    HTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
