
from abc import ABC, abstractmethod

from models.product import Product, ProductSearchRequest, ProductSource


class BaseShoppingProvider(ABC):
    """
    Common interface for all shopping website integrations.

    Every shopping provider must implement the search method.
    """

    source: ProductSource

    @abstractmethod
    async def search(
        self,
        request: ProductSearchRequest
    ) -> list[Product]:
        """
        Search products on the shopping website.

        Returns:
            A list of validated Product objects.
        """
        raise NotImplementedError
