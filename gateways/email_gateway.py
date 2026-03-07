class EmailGateway:
    """Safe stub: draft only, no send."""

    def __init__(self, logger):
        self.logger = logger

    def draft_email(self, to: str, subject: str, body: str):
        self.logger.info("Email drafted to=%s subject=%s", to, subject)
        return {"status": "drafted", "to": to, "subject": subject, "body": body, "sent": False}

    def send_email(self, *_args, **_kwargs):
        self.logger.warning("Blocked send_email attempt (governance required)")
        return {"status": "blocked", "message": "Sending is disabled in safe stub mode."}
