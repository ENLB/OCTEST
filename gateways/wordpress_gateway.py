class WordPressGateway:
    """Safe stub: read/draft only, no publish."""

    def __init__(self, logger):
        self.logger = logger

    def list_posts(self):
        return [{"id": 1, "title": "Sample Post", "status": "published"}]

    def draft_post(self, title: str, content: str):
        self.logger.info("WordPress draft created title=%s", title)
        return {"status": "draft", "title": title, "content": content}

    def publish_post(self, *_args, **_kwargs):
        self.logger.warning("Blocked publish_post attempt")
        return {"status": "blocked", "message": "Publishing disabled in safe stub mode."}
