
from decimal import Decimal
from urllib.parse import urlparse

import streamlit as st

from models.product import Product


# --------------------------------------------------
# FORMATTING HELPERS
# --------------------------------------------------

def format_price(price: Decimal | None) -> str:
    """Format prices in Indian Rupees."""

    if price is None:
        return "Price unavailable"

    return f"₹{price:,.2f}"


def calculate_discount(
    original_price: Decimal | None,
    current_price: Decimal | None
) -> int | None:
    """Calculate discount percentage when valid prices exist."""

    if (
        original_price is None
        or current_price is None
        or original_price <= 0
        or current_price >= original_price
    ):
        return None

    return round(
        float((original_price - current_price) / original_price * 100)
    )


def is_valid_url(url: str | None) -> bool:
    """Accept only HTTP and HTTPS links."""

    if not url:
        return False

    try:
        parsed = urlparse(url)

        return (
            parsed.scheme in ("http", "https")
            and bool(parsed.netloc)
        )

    except (ValueError, TypeError):
        return False


# --------------------------------------------------
# PRODUCT HEADER
# --------------------------------------------------

def render_results_header(
    total_results: int,
    query: str | None = None
):
    """Display the product results heading."""

    st.markdown(
        """
        <div class="section-title">
            Your discoveries.
        </div>
        <div class="section-caption">
            Explore products selected from your requirements.
        </div>
        """,
        unsafe_allow_html=True
    )

    if query:
        st.caption(f"Search: {query}")

    st.caption(f"{total_results} product(s) found")


# --------------------------------------------------
# EMPTY RESULTS
# --------------------------------------------------

def render_empty_state(message: str | None = None):
    """Display an attractive empty search state."""

    message = message or (
        "No products are available yet. "
        "Try another search or check back when a shopping "
        "provider is connected."
    )

    st.markdown(
        """
        <div class="product-empty-state">
            <div class="empty-icon">✦</div>
            <div class="empty-title">
                Your next discovery awaits.
            </div>
            <div class="empty-description">
                Products matching your requirements will appear here.
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.info(message)


# --------------------------------------------------
# SINGLE PRODUCT CARD
# --------------------------------------------------

def render_product_card(product: Product):
    """Render one product using validated product information."""

    with st.container(border=True):

        # Product image
        if is_valid_url(product.image_url):

            st.image(
                product.image_url,
                use_container_width=True
            )

        else:

            st.markdown(
                """
                <div class="product-image-placeholder">
                    <span>✦</span>
                    <small>PRODUCT IMAGE UNAVAILABLE</small>
                </div>
                """,
                unsafe_allow_html=True
            )

        # Product name and brand
        st.markdown(
            f"**{product.name}**"
        )

        if product.brand:
            st.caption(product.brand)

        # Product price
        if product.price is not None:

            st.markdown(
                f"### {format_price(product.price)}"
            )

        else:

            st.markdown("**Price unavailable**")

        # Original price and discount
        discount = calculate_discount(
            product.original_price,
            product.price
        )

        if product.original_price is not None:

            if discount is not None:

                st.markdown(
                    f"""
                    <div class="product-discount">
                        <span class="old-price">
                            {format_price(product.original_price)}
                        </span>
                        <span class="discount-badge">
                            {discount}% OFF
                        </span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

            else:

                st.caption(
                    f"Listed original price: "
                    f"{format_price(product.original_price)}"
                )

        # Shopping source
        source_name = product.source.value

        st.markdown(
            f"""
            <div class="product-source">
                AVAILABLE FROM &nbsp; ✦ &nbsp; {source_name}
            </div>
            """,
            unsafe_allow_html=True
        )

        # Rating
        if product.rating is not None:

            rating_text = f"⭐ {product.rating:.1f}/5"

            if product.review_count is not None:

                rating_text += (
                    f" · {product.review_count:,} reviews"
                )

            st.caption(rating_text)

        # Availability
        if product.availability is True:

            st.success("In stock", icon="✓")

        elif product.availability is False:

            st.warning("Currently unavailable")

        else:

            st.caption("Availability not verified")

        # Description
        if product.description:

            with st.expander("Product description"):

                st.write(product.description)

        # Specifications
        if product.specifications:

            with st.expander("View specifications"):

                for key, value in product.specifications.items():

                    st.markdown(f"**{key}:** {value}")

        # Original product page
        if is_valid_url(product.product_url):

            st.link_button(
                f"VISIT {source_name.upper()} ↗",
                product.product_url,
                use_container_width=True
            )

        else:

            st.caption("Original product link unavailable")


# --------------------------------------------------
# PRODUCT GRID
# --------------------------------------------------

def render_products(
    products: list[Product],
    query: str | None = None,
    columns: int = 3
):
    """
    Display multiple products in a responsive grid.

    This function accepts products from any shopping provider.
    """

    if not products:

        render_empty_state()
        return

    render_results_header(
        total_results=len(products),
        query=query
    )

    columns = max(1, min(columns, 4))

    for start in range(0, len(products), columns):

        product_columns = st.columns(columns)

        current_batch = products[start:start + columns]

        for column, product in zip(
            product_columns,
            current_batch
        ):

            with column:

                render_product_card(product)
