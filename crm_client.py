"""REST-адаптер варианта 13: передача статуса оплаты счёта в CRM."""
import json
import logging
from pathlib import Path

import requests


LOGGER = logging.getLogger("crm_sync")


def load_config(path="config.json"):
    """Загрузка адреса CRM без хранения секретов в исходном коде."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return data["crm_base_url"].rstrip("/"), data.get("crm_webhook_path", "").strip("/"), data.get("timeout_seconds", 5)


class CRMClient:
    """Клиент локального эмулятора 1С:CRM REST API."""

    def __init__(self, base_url, webhook_path="", timeout=5):
        path = webhook_path.strip("/")
        self.root = f"{base_url.rstrip('/')}/{path}" if path else base_url.rstrip("/")
        self.timeout = timeout

    def _call(self, method, payload):
        url = f"{self.root}/{method}.json"
        try:
            response = requests.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            result = response.json()
            LOGGER.info("operation=%s status=%s crm_id=%s", method, response.status_code, result.get("result"))
            return result
        except requests.RequestException as error:
            LOGGER.error("operation=%s status=connection_error error=%s", method, error)
            raise ConnectionError(f"CRM недоступна: {error}") from error

    def find_deal_by_invoice(self, invoice_id):
        result = self._call("crm.deal.list", {"filter": {"UF_INVOICE_ID": str(invoice_id)}})
        return result.get("result", [])

    def update_payment_status(self, invoice_id, client_name, amount, status):
        """Создаёт или обновляет сделку; повторный счёт не дублируется."""
        existing = self.find_deal_by_invoice(invoice_id)
        fields = {"TITLE": f"Счёт №{invoice_id}: {client_name}", "UF_INVOICE_ID": str(invoice_id),
                  "OPPORTUNITY": amount, "UF_PAYMENT_STATUS": status}
        if existing:
            return self._call("crm.deal.update", {"id": existing[0]["ID"], "fields": fields})
        return self._call("crm.deal.add", {"fields": fields})


def sync_payment(client, payment):
    return client.update_payment_status(payment["invoice_id"], payment["client"], payment["amount"], payment["status"])


def load_payments(path="data/payments.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    logging.basicConfig(filename="crm_sync.log", level=logging.INFO,
                        format="%(asctime)s [%(levelname)s] %(message)s", encoding="utf-8")
    url, webhook, timeout = load_config()
    crm = CRMClient(url, webhook, timeout)
    for payment in load_payments():
        print(sync_payment(crm, payment))
