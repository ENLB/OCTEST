from gateways.browser_gateway import BrowserGateway
from gateways.email_gateway import EmailGateway
from gateways.filesystem_gateway import FilesystemGateway
from gateways.woocommerce_gateway import WooCommerceGateway
from gateways.telegram_gateway import TelegramGateway
from gateways.woocommerce_gateway import WooCommerceGateway
from gateways.whatsapp_gateway import WhatsAppGateway
from gateways.wordpress_gateway import WordPressGateway


class GatewayManager:
    def __init__(self, base_path: str, logger):
        self.gateways = {
            "browser": BrowserGateway(logger),
            "email": EmailGateway(logger),
            "wordpress": WordPressGateway(logger),
            "woocommerce": WooCommerceGateway(logger),
            "filesystem": FilesystemGateway(base_path, logger),
            "whatsapp": WhatsAppGateway(logger),
            "telegram": TelegramGateway(logger),
        }

    def get(self, name: str):
        return self.gateways[name]
