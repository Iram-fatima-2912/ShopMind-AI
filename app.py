
import asyncio
from pathlib import Path
import streamlit as st
import textwrap
from dotenv import load_dotenv
from integrations.serpapi_provider import SerpApiShoppingProvider

from modules.product_display import (
    render_products,
    is_valid_url
)
from modules.product_comparison import ProductComparisonEngine
from integrations.registry import ProviderRegistry
from modules.search_service import ProductSearchService


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="ShopMind AI | Luxury Shopping",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="collapsed"
)


# --------------------------------------------------
# HTML RENDERING HELPER
# --------------------------------------------------

def render_html(content):
    st.html(textwrap.dedent(content))


# --------------------------------------------------
# LOAD CSS
# --------------------------------------------------

css_file = Path("assets/style.css")

if css_file.exists():
    st.html(
        f"<style>{css_file.read_text(encoding='utf-8')}</style>"
    )


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "search_query" not in st.session_state:
    st.session_state.search_query = ""

if "search_history" not in st.session_state:
    st.session_state.search_history = []

if "product_search_service" not in st.session_state:
    registry = ProviderRegistry()

    try:
        google_shopping_provider = SerpApiShoppingProvider()
        registry.register(google_shopping_provider)

    except Exception as error:
        st.warning(
            f"Google Shopping integration unavailable: {error}"
        )

    st.session_state.product_search_service = (
        ProductSearchService(registry)
    )

if "product_search_response" not in st.session_state:
    st.session_state.product_search_response = None

if "comparison_products" not in st.session_state:
    st.session_state.comparison_products = {}


# --------------------------------------------------
# SHOPPING SOURCES
# --------------------------------------------------

shopping_sources = [
    "Amazon India",
    "Flipkart",
    "Croma",
    "Reliance Digital",
    "Meesho",
    "Myntra"
]


# --------------------------------------------------
# TOP NAVIGATION
# --------------------------------------------------

nav1, nav2, nav3 = st.columns([1.2, 3.5, 0.7])

with nav1:

    render_html("""
        <div style="padding:10px 0;">
            <div class="top-brand">SHOPMIND<span>.</span></div>
            <div class="brand-sub">INTELLIGENT SHOPPING</div>
        </div>
    """)

with nav2:

    page = st.radio(
        "Main navigation",
        ["DISCOVER", "COMPARE", "HISTORY", "ABOUT"],
        horizontal=True,
        label_visibility="collapsed",
        key="main_navigation"
    )

with nav3:

    render_html("""
        <div style="text-align:right;padding-top:10px;
        color:#D6B16A;font-size:22px;">✦</div>
    """)

render_html('<div class="top-line"></div>')


# ==================================================
# DISCOVER PAGE
# ==================================================

if page == "DISCOVER":

    render_html("""
        <section class="hero">

            <div class="hero-content">

                <div class="hero-label">
                    ✦ THE FUTURE OF INTELLIGENT SHOPPING
                </div>

                <h1>
                    FIND YOUR<br>
                    NEXT <span>TREASURE.</span>
                </h1>

                <p class="hero-description">
                    Discover products that understand your needs.
                    Explore India's shopping destinations with the
                    intelligence of AI and the elegance of a
                    personalized shopping experience.
                </p>

            </div>

            <div class="hero-visual">

                <div class="visual-ring"></div>
                <div class="visual-ring second"></div>

                <div class="visual-emblem">
                    <span>✦</span>
                </div>

            </div>

            <div class="hero-side-note">
                INTELLIGENT DISCOVERY
                <strong>SHOP SMARTER.</strong>
                EXPERIENCE BETTER.
            </div>

        </section>
    """)

    st.write("")

    render_html("""
        <div class="section-title">Tell us what you desire.</div>
        <div class="section-caption">
            Describe your perfect product. Let intelligence find the match.
        </div>
    """)

    st.write("")

    render_html('<div class="search-box">')

    query = st.text_area(
        "Your shopping requirements",
        placeholder=(
            "Example: I want a premium smartphone under ₹30,000 "
            "with an excellent camera, powerful processor, "
            "256GB storage and long battery life..."
        ),
        height=105,
        label_visibility="collapsed",
        key="shopping_prompt"
    )

    search_col, info_col = st.columns([1, 3])

    with search_col:

        search_clicked = st.button(
            "✦  DISCOVER PRODUCTS",
            use_container_width=True
        )

    with info_col:

        render_html("""
            <div style="padding:12px 8px;color:#B9A5A0;
            font-size:10px;letter-spacing:.5px;">
                YOUR REQUIREMENTS · OUR INTELLIGENCE · THE PERFECT MATCH
            </div>
        """)

    st.write("")

    # ----------------------------------------------
    # PRODUCT SEARCH BUTTON
    # ----------------------------------------------

    if search_clicked:

        if query.strip():

            cleaned_query = query.strip()

            st.session_state.search_query = cleaned_query

            if cleaned_query not in st.session_state.search_history:

                st.session_state.search_history.insert(
                    0,
                    cleaned_query
                )

            # Clear previous comparison when a new search starts.
            st.session_state.comparison_products.clear()

            try:

                with st.spinner(
                    "Searching for matching products..."
                ):

                    response = asyncio.run(
                        st.session_state
                        .product_search_service
                        .search_products(
                            query=cleaned_query
                        )
                    )

                    st.session_state.product_search_response = response

            except Exception as error:

                st.session_state.product_search_response = None

                st.error(
                    f"Something went wrong while searching: {error}"
                )

        else:

            st.warning(
                "Please describe the product you want."
            )

    # ----------------------------------------------
    # PRODUCT DISCOVERY RESULTS
    # ----------------------------------------------

    if st.session_state.search_query:

        st.write("")
        st.divider()

        response = st.session_state.product_search_response

        if response:

            render_products(
                products=response.products,
                query=response.query,
                columns=3
            )

            # --------------------------------------
            # PRODUCT COMPARISON SELECTION
            # --------------------------------------

            if response.products:

                st.write("")

                with st.expander(
                    "✦ SELECT PRODUCTS TO COMPARE"
                ):

                    st.caption(
                        "Select at least two products to compare "
                        "their prices, specifications, ratings "
                        "and AI recommendation scores."
                    )

                    current_keys = {
                        f"{product.source.value}:{product.product_id}"
                        for product in response.products
                    }

                    # Remove selections that do not belong
                    # to the current search results.
                    for saved_key in list(
                        st.session_state.comparison_products.keys()
                    ):

                        if saved_key not in current_keys:

                            st.session_state.comparison_products.pop(
                                saved_key,
                                None
                            )

                    for product in response.products:

                        product_key = (
                            f"{product.source.value}:"
                            f"{product.product_id}"
                        )

                        selected = st.checkbox(
                            (
                                f"{product.name} "
                                f"— {product.source.value}"
                            ),
                            value=(
                                product_key
                                in st.session_state.comparison_products
                            ),
                            key=f"compare_select_{product_key}"
                        )

                        if selected:

                            st.session_state.comparison_products[
                                product_key
                            ] = product

                        else:

                            st.session_state.comparison_products.pop(
                                product_key,
                                None
                            )

                    selected_count = len(
                        st.session_state.comparison_products
                    )

                    st.caption(
                        f"{selected_count} product(s) selected."
                    )

                    if selected_count >= 2:

                        st.success(
                            "Products selected! Open the COMPARE "
                            "page to see the comparison."
                        )

                    else:

                        st.info(
                            "Select at least two products."
                        )

            # --------------------------------------
            # PROVIDER ERRORS
            # --------------------------------------

            if response.errors:

                with st.expander(
                    "Search provider details"
                ):

                    for error in response.errors:

                        st.warning(
                            f"{error.source}: {error.message}"
                        )

            # --------------------------------------
            # PROVIDERS NOT CONNECTED
            # --------------------------------------

            if response.unavailable_sources:

                with st.expander(
                    "Shopping sources not connected"
                ):

                    for source in response.unavailable_sources:

                        st.write(
                            f"• {source.value}"
                        )

        else:

            st.info(
                "Your search was saved, but the search service did not "
                "return a response. Please try again."
            )

        st.write("")

        # ------------------------------------------
        # SHOPPING DESTINATIONS
        # ------------------------------------------

        render_html("""
            <div class="section-title">Explore our destinations.</div>
            <div class="section-caption">
                One intelligent experience. Multiple shopping destinations.
            </div>
        """)

        st.write("")

        source_icons = ["◈", "✦", "◇", "◉", "✧", "◆"]

        source_columns = st.columns(3)

        for index, source in enumerate(shopping_sources):

            with source_columns[index % 3]:

                render_html(f"""
                    <div class="source-card">
                        <div style="
                            color:#D6B16A;
                            font-size:20px;
                            margin-bottom:8px;">
                            {source_icons[index]}
                        </div>

                        {source}

                        <div style="
                            color:#987F78;
                            font-size:9px;
                            font-weight:400;
                            margin-top:7px;">
                            CONNECTING SOON
                        </div>
                    </div>
                """)

        st.write("")

        # ------------------------------------------
        # FEATURES
        # ------------------------------------------

        render_html("""
            <div class="section-title">A smarter way to shop.</div>
            <div class="section-caption">
                Everything you need to make confident shopping decisions.
            </div>
        """)

        st.write("")

        features = [
            (
                "✦",
                "AI Product Discovery",
                "Describe your requirements and discover matching products."
            ),
            (
                "⚖",
                "Intelligent Comparison",
                "Compare prices, specifications and product features."
            ),
            (
                "◇",
                "Personalized Recommendations",
                "Discover products selected according to your needs."
            ),
            (
                "◷",
                "Shopping History",
                "Keep your product searches and order records organized."
            )
        ]

        feature_columns = st.columns(4)

        for index, (icon, title, description) in enumerate(features):

            with feature_columns[index]:

                render_html(f"""
                    <div class="feature-card">
                        <div class="feature-icon">{icon}</div>
                        <div class="feature-title">{title}</div>
                        <div class="feature-description">
                            {description}
                        </div>
                    </div>
                """)


# ==================================================
# COMPARE PAGE
# ==================================================

elif page == "COMPARE":

    render_html("""
        <div class="section-title">The art of comparison.</div>
        <div class="section-caption">
            Explore product differences and find your perfect choice.
        </div>
    """)

    st.write("")

    selected_products = list(
        st.session_state.comparison_products.values()
    )

    if len(selected_products) < 2:

        st.info(
            "Select at least two products from the DISCOVER page "
            "to start comparing."
        )

        if st.button(
            "GO TO DISCOVER",
            use_container_width=True
        ):

            st.session_state.main_navigation = "DISCOVER"
            st.rerun()

    else:

        comparison_engine = ProductComparisonEngine()

        recommendation_summary = (
            st.session_state.product_search_response.recommendation_summary
            if st.session_state.product_search_response
            else {}
        )

        try:

            comparison = comparison_engine.compare(
                products=selected_products,
                recommendation_summary=recommendation_summary
            )

            highlights = comparison["highlights"]

            # --------------------------------------
            # COMPARISON HIGHLIGHTS
            # --------------------------------------

            st.markdown("### ✦ Comparison highlights")

            highlight_columns = st.columns(3)

            with highlight_columns[0]:

                st.metric(
                    "Lowest Price",
                    highlights["lowest_price"] or "Unavailable"
                )

            with highlight_columns[1]:

                st.metric(
                    "Highest Rating",
                    highlights["highest_rating"] or "Unavailable"
                )

            with highlight_columns[2]:

                st.metric(
                    "Best Discount",
                    highlights["highest_discount"] or "Unavailable"
                )

            if highlights["recommended_product"]:

                st.success(
                    "Highest AI recommendation score: "
                    + highlights["recommended_product"]
                )

            st.divider()

            # --------------------------------------
            # SIDE-BY-SIDE PRODUCT COMPARISON
            # --------------------------------------

            st.markdown("### Product comparison")

            product_columns = st.columns(
                len(comparison["products"])
            )

            for column, product_data in zip(
                product_columns,
                comparison["products"]
            ):

                with column:

                    st.markdown(
                        f"#### {product_data['name']}"
                    )

                    st.caption(
                        product_data["source"]
                    )

                    if is_valid_url(
                        product_data["image_url"]
                    ):

                        st.image(
                            product_data["image_url"],
                            use_container_width=True
                        )

                    else:

                        st.caption(
                            "Product image unavailable"
                        )

                    # Price
                    if product_data["price"] is not None:

                        st.metric(
                            "Price",
                            f"₹{product_data['price']:,.2f}"
                        )

                    else:

                        st.metric(
                            "Price",
                            "Unavailable"
                        )

                    # Discount
                    discount = product_data[
                        "discount_percentage"
                    ]

                    st.write(
                        "**Discount:** "
                        + (
                            f"{discount}%"
                            if discount is not None
                            else "Unavailable"
                        )
                    )

                    # Rating
                    rating = product_data["rating"]

                    st.write(
                        "**Rating:** "
                        + (
                            str(rating) + " / 5"
                            if rating is not None
                            else "Unavailable"
                        )
                    )

                    # Reviews
                    review_count = product_data["review_count"]

                    st.write(
                        "**Reviews:** "
                        + (
                            str(review_count)
                            if review_count is not None
                            else "Unavailable"
                        )
                    )

                    # Availability
                    availability = product_data["availability"]

                    if availability is True:

                        st.success("Available")

                    elif availability is False:

                        st.error("Unavailable")

                    else:

                        st.info("Availability unknown")

                    # AI score
                    score = product_data[
                        "recommendation_score"
                    ]

                    if score is not None:

                        st.metric(
                            "AI Recommendation Score",
                            f"{score:.2f}/100"
                        )

                    else:

                        st.caption(
                            "AI recommendation score unavailable"
                        )

                    # Score breakdown
                    score_breakdown = product_data[
                        "score_breakdown"
                    ]

                    if score_breakdown:

                        with st.expander(
                            "AI score details"
                        ):

                            for score_name, score_value in (
                                score_breakdown.items()
                            ):

                                st.write(
                                    f"**{score_name.replace('_', ' ').title()}:** "
                                    f"{score_value}"
                                )

                    # Specifications
                    with st.expander(
                        "View specifications"
                    ):

                        specifications = product_data[
                            "specifications"
                        ]

                        if specifications:

                            for name, value in specifications.items():

                                st.write(
                                    f"**{name}:** {value}"
                                )

                        else:

                            st.caption(
                                "No specifications available."
                            )

                    # Shopping link
                    if is_valid_url(
                        product_data["product_url"]
                    ):

                        st.link_button(
                            "View Product",
                            product_data["product_url"],
                            use_container_width=True
                        )

            # --------------------------------------
            # COMMON SPECIFICATION COMPARISON
            # --------------------------------------

            st.divider()

            st.markdown("### Shared specifications")

            common_specs = comparison[
                "common_specifications"
            ]

            if common_specs:

                for specification, values in common_specs.items():

                    st.markdown(
                        f"**{specification}**"
                    )

                    spec_columns = st.columns(
                        len(comparison["products"])
                    )

                    for column, product_data in zip(
                        spec_columns,
                        comparison["products"]
                    ):

                        with column:

                            st.caption(
                                product_data["name"]
                            )

                            st.write(
                                values[product_data["name"]]
                            )

            else:

                st.info(
                    "No common specification fields were found."
                )

            # --------------------------------------
            # CLEAR COMPARISON
            # --------------------------------------

            st.divider()

            if st.button(
                "CLEAR COMPARISON",
                use_container_width=True
            ):

                st.session_state.comparison_products.clear()
                st.rerun()

        except Exception as error:

            st.error(
                f"Unable to compare products: {error}"
            )


# ==================================================
# HISTORY PAGE
# ==================================================

elif page == "HISTORY":

    render_html("""
        <div class="section-title">Your discoveries.</div>
        <div class="section-caption">
            Revisit your previous shopping searches.
        </div>
    """)

    st.write("")

    if st.session_state.search_history:

        for item in st.session_state.search_history:

            # Escape user-provided search text before HTML rendering.
            import html

            safe_item = html.escape(item)

            render_html(f"""
                <div class="source-card"
                     style="text-align:left;margin-bottom:10px;">
                    ✦ &nbsp; {safe_item}
                </div>
            """)

    else:

        st.info(
            "Your shopping searches will appear here."
        )


# ==================================================
# ABOUT PAGE
# ==================================================

elif page == "ABOUT":

    render_html("""
        <div class="section-title">Beyond ordinary shopping.</div>
        <div class="section-caption">
            An intelligent shopping experience built around you.
        </div>

        <div class="feature-card" style="margin-top:25px;">

            <div class="feature-title">
                WELCOME TO SHOPMIND AI
            </div>

            <div class="feature-description">
                ShopMind AI is an AI-powered shopping assistant designed
                to understand natural-language product requirements,
                discover products from supported Indian shopping platforms,
                compare specifications and provide grounded recommendations.
            </div>

        </div>
    """)


# ==================================================
# FOOTER
# ==================================================

render_html("""
    <div style="
        text-align:center;
        padding:35px 10px 15px;
        margin-top:35px;
        border-top:1px solid rgba(214,177,106,.15);
        color:#987F78;
        font-size:10px;
        letter-spacing:1.5px;">

        SHOPMIND AI &nbsp; ✦ &nbsp; INTELLIGENCE MEETS ELEGANCE

        <div style="margin-top:8px;letter-spacing:.5px;">
            A SMARTER WAY TO DISCOVER PRODUCTS
        </div>

    </div>
""")
