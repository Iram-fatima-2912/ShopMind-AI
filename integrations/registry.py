
from integrations.base import BaseShoppingProvider
from models.product import ProductSource


class ProviderRegistry:
    """
    Maintains all registered shopping website integrations.
    """

    def __init__(self):
        self._providers: dict[ProductSource, BaseShoppingProvider] = {}

    def register(self, provider: BaseShoppingProvider):
        """
        Register a shopping website integration.
        """

        if provider.source in self._providers:
            raise ValueError(
                f"{provider.source.value} is already registered."
            )

        self._providers[provider.source] = provider

    def get_provider(
        self,
        source: ProductSource
    ) -> BaseShoppingProvider | None:

        return self._providers.get(source)

    def get_available_providers(
        self,
        sources: list[ProductSource]
    ) -> list[BaseShoppingProvider]:

        return [
            self._providers[source]
            for source in sources
            if source in self._providers
        ]

    def get_registered_sources(self) -> list[ProductSource]:

        return list(self._providers.keys())

    def is_registered(self, source: ProductSource) -> bool:

        return source in self._providers
