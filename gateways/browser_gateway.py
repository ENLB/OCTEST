class BrowserGateway:
    """Safe stub: read-only operations only."""

    def __init__(self, logger):
        self.logger = logger

    def read_page(self, url: str):
        return {"url": url, "content": "Stub page content"}

    def submit_form(self, *_args, **_kwargs):
        self.logger.warning("Blocked submit_form attempt")
        return {"status": "blocked", "message": "Form submission disabled by default."}
