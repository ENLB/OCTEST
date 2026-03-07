import os

try:
    import requests
except Exception:
    requests = None


class WhatsAppGateway:
    """Governed connector: supports draft + send."""

    def __init__(self, logger):
        self.logger = logger

    def draft_message(self, to: str, message: str):
        self.logger.info("WhatsApp draft created to=%s", to)
        return {"status": "draft", "channel": "whatsapp", "to": to, "message": message}

    def send_message(self, to: str, message: str):
        token = os.getenv("WHATSAPP_ACCESS_TOKEN", "")
        phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "")
        if token and phone_id and requests is not None:
            try:
                url = f"https://graph.facebook.com/v20.0/{phone_id}/messages"
                payload = {
                    "messaging_product": "whatsapp",
                    "to": to,
                    "type": "text",
                    "text": {"body": message},
                }
                resp = requests.post(
                    url,
                    headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                    json=payload,
                    timeout=20,
                )
                resp.raise_for_status()
                return {"status": "sent", "channel": "whatsapp", "to": to, "provider": "whatsapp_cloud", "response": resp.json()}
            except Exception as exc:
                return {"status": "error", "channel": "whatsapp", "message": str(exc)}

        self.logger.info("WhatsApp send executed in stub mode to=%s", to)
        return {
            "status": "sent",
            "channel": "whatsapp",
            "to": to,
            "message": message,
            "provider": "stub",
            "note": "Set WHATSAPP_ACCESS_TOKEN and WHATSAPP_PHONE_NUMBER_ID for live sending.",
        }
