class WooCommerceGateway:
    """Safe stub: read-only."""

    def __init__(self, logger):
        self.logger = logger

    def get_orders(self, limit: int = 10):
        return [
            {"id": 101, "customer": "SEVCURA Buyer", "total": 249.99, "status": "processing"},
            {"id": 102, "customer": "Clinic Team", "total": 89.50, "status": "on-hold"},
        ][:limit]
