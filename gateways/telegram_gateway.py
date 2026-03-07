import os

try:
    import requests
except Exception:
    requests = None


class TelegramGateway:
    """Governed connector: supports draft + send."""

    def __init__(self, logger):
        self.logger = logger

    def draft_message(self, chat_id: str, message: str):
        self.logger.info("Telegram draft created chat_id=%s", chat_id)
        return {"status": "draft", "channel": "telegram", "chat_id": chat_id, "message": message}

    def send_message(self, chat_id: str, message: str):
        bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "")
        if bot_token and requests is not None:
            try:
                url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
                payload = {"chat_id": chat_id, "text": message}
                resp = requests.post(url, json=payload, timeout=20)
                resp.raise_for_status()
                return {"status": "sent", "channel": "telegram", "chat_id": chat_id, "provider": "telegram_bot", "response": resp.json()}
            except Exception as exc:
                return {"status": "error", "channel": "telegram", "message": str(exc)}

        self.logger.info("Telegram send executed in stub mode chat_id=%s", chat_id)
        return {
            "status": "sent",
            "channel": "telegram",
            "chat_id": chat_id,
            "message": message,
            "provider": "stub",
            "note": "Set TELEGRAM_BOT_TOKEN for live sending.",
        }
