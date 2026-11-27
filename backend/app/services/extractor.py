import json
import re
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Tuple
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup

from backend.app.models.schemas import (
    ExtractedProductData,
    FieldProvenance,
    ExtractionStatus,
    ProductSpecification,
    CustomerReviewItem,
)


def clean_text(text: Optional[str]) -> Optional[str]:
    if not text:
        return None

    cleaned = re.sub(r"\s+", " ", str(text)).strip()
    return cleaned if cleaned else None


def parse_json_ld_scripts(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """Safely extracts JSON-LD objects, including nested graphs."""

    results: List[Dict[str, Any]] = []

    def collect_objects(value: Any) -> None:
        if isinstance(value, list):
            for item in value:
                collect_objects(item)

        elif isinstance(value, dict):
            results.append(value)

            for key in ("@graph", "@included"):
                nested = value.get(key)

                if isinstance(nested, (list, dict)):
                    collect_objects(nested)

    scripts = soup.find_all(
        "script",
        type=lambda value: (
            isinstance(value, str)
            and "ld+json" in value.lower()
        )
    )

    for script in scripts:
        raw_json = script.string or script.get_text()

        if not raw_json or not raw_json.strip():
            continue

        try:
            parsed = json.loads(raw_json.strip())
            collect_objects(parsed)

        except (json.JSONDecodeError, TypeError, ValueError):
            continue

    return results


def find_product_node_in_json_ld(
    nodes: List[Dict[str, Any]]
) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """Identifies the most informative Schema.org Product node."""

    all_types: List[str] = []
    product_candidates: List[Dict[str, Any]] = []

    def is_product_type(value: Any) -> bool:
        if not isinstance(value, str):
            return False

        normalized = value.strip().rstrip("/")
        normalized = re.split(r"[/#]", normalized)[-1]

        return normalized.lower() in {
            "product",
            "productmodel",
        }

    for node in nodes:
        if not isinstance(node, dict):
            continue

        node_type = node.get("@type")

        types = (
            node_type
            if isinstance(node_type, list)
            else [node_type]
        )

        for item_type in types:
            if not isinstance(item_type, str):
                continue

            all_types.append(item_type)

            if is_product_type(item_type):
                product_candidates.append(node)

    if not product_candidates:
        return None, all_types

    product_candidates.sort(
        key=lambda node: sum(
            bool(node.get(field))
            for field in (
                "name",
                "image",
                "offers",
                "brand",
                "description",
                "aggregateRating",
            )
        ),
        reverse=True,
    )

    return product_candidates[0], all_types


def extract_product_data(
    html: str,
    target_url: str
) -> ExtractedProductData:
    """
    Deterministic product extraction pipeline.

    Extraction priority:
    1. Schema.org JSON-LD
    2. OpenGraph metadata
    3. Twitter metadata
    4. HTML microdata
    5. Visible HTML content
    """

    now_iso = datetime.now(timezone.utc).isoformat()

    soup = BeautifulSoup(html or "", "html.parser")

    parsed_url = urlparse(target_url)
    domain_name = parsed_url.hostname or parsed_url.netloc
    is_https = parsed_url.scheme.lower() == "https"

    json_ld_nodes = parse_json_ld_scripts(soup)

    product_ld, ld_types = find_product_node_in_json_ld(
        json_ld_nodes
    )

    data = ExtractedProductData()

    data.is_https = is_https
    data.raw_ld_types = ld_types
    data.has_structured_data = bool(ld_types)
    data.has_product_structured_data = product_ld is not None

    def make_provenance(
        val: Optional[Any],
        status: ExtractionStatus,
        method: str,
        notes: str,
        is_derived: bool = False,
        uncertainty: Optional[str] = None,
        source_url: Optional[str] = None,
    ) -> FieldProvenance:

        return FieldProvenance(
            value=val,
            status=status,
            source_method=method,
            source_url=source_url or target_url,
            retrieval_timestamp=now_iso,
            is_derived=is_derived,
            uncertainty_note=uncertainty,
            notes=notes,
        )

    def first_offer() -> Dict[str, Any]:
        if not product_ld:
            return {}

        offers = product_ld.get("offers")

        if isinstance(offers, dict):
            return offers

        if isinstance(offers, list):
            for offer in offers:
                if isinstance(offer, dict):
                    return offer

        return {}

    def extract_object_name(value: Any) -> Optional[str]:
        if isinstance(value, str):
            return clean_text(value)

        if isinstance(value, dict):
            return clean_text(value.get("name"))

        return None

    # ---------------------------------------------------------
    # 1. DOMAIN
    # ---------------------------------------------------------

    data.domain = make_provenance(
        domain_name,
        ExtractionStatus.AVAILABLE if domain_name else ExtractionStatus.UNAVAILABLE,
        "URL Analysis",
        f"Target host parsed from URL: {domain_name}"
        if domain_name else "Could not identify the target host",
    )

    # ---------------------------------------------------------
    # 2. CANONICAL URL
    # ---------------------------------------------------------

    canonical_link = soup.find(
        "link",
        rel=lambda value: (
            value
            and "canonical" in [
                item.lower() for item in (
                    value if isinstance(value, list)
                    else value.split()
                )
            ]
        )
    )

    canonical_url = None

    if canonical_link and canonical_link.get("href"):
        canonical_url = urljoin(
            target_url,
            canonical_link["href"].strip()
        )

    if canonical_url:
        data.canonical_url = make_provenance(
            canonical_url,
            ExtractionStatus.AVAILABLE,
            "HTML Link Tag (canonical)",
            "Declared canonical product URL",
        )
    else:
        data.canonical_url = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "HTML Link Tag",
            "No canonical URL tag declared on the page",
        )

    # ---------------------------------------------------------
    # 3. PRODUCT TITLE
    # ---------------------------------------------------------

    title_found = None
    title_source = None
    title_derived = False

    invalid_titles = {
        "add to your order",
        "add to cart",
        "buy now",
        "shopping cart",
        "cart",
        "checkout",
        "product details",
        "product information",
        "home",
        "login",
        "sign in",
        "sign up",
        "access denied",
        "captcha",
        "page not found",
        "error",
    }

    def is_valid_title(value: Optional[str]) -> bool:
        if not value:
            return False

        normalized = value.strip().lower()

        if normalized in invalid_titles:
            return False

        if len(normalized) < 3:
            return False

        return True

    if product_ld:
        title_found = clean_text(product_ld.get("name"))

        if is_valid_title(title_found):
            title_source = "Schema.org JSON-LD (Product.name)"
        else:
            title_found = None

    if not title_found:
        og_title = (
            soup.find("meta", property="og:title")
            or soup.find("meta", attrs={"name": "og:title"})
        )

        if og_title and og_title.get("content"):
            candidate = clean_text(og_title["content"])

            if is_valid_title(candidate):
                title_found = candidate
                title_source = "OpenGraph Meta Tag (og:title)"

    if not title_found:
        tw_title = soup.find(
            "meta",
            attrs={"name": "twitter:title"}
        )

        if tw_title and tw_title.get("content"):
            candidate = clean_text(tw_title["content"])

            if is_valid_title(candidate):
                title_found = candidate
                title_source = "Twitter Card Meta Tag"

    if not title_found:
        h1_tag = soup.find("h1")

        if h1_tag:
            candidate = clean_text(h1_tag.get_text())

            if is_valid_title(candidate):
                title_found = candidate
                title_source = "HTML Main Heading (h1)"
                title_derived = True

    if not title_found and soup.title:
        candidate = clean_text(soup.title.get_text())

        if is_valid_title(candidate):
            title_found = candidate
            title_source = "HTML Document Title"
            title_derived = True

    if title_found:
        data.title = make_provenance(
            title_found,
            ExtractionStatus.AVAILABLE,
            title_source or "HTML Metadata",
            f"Extracted product title: {title_found}",
            is_derived=title_derived,
        )
    else:
        data.title = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "All Extraction Strategies",
            "Could not identify a reliable product title",
        )

    # ---------------------------------------------------------
    # 4. PRODUCT IMAGE
    # ---------------------------------------------------------

    image_found = None
    image_source = None

    if product_ld and product_ld.get("image"):
        raw_img = product_ld["image"]

        if isinstance(raw_img, str):
            image_found = raw_img
            image_source = "Schema.org JSON-LD (Product.image)"

        elif isinstance(raw_img, list):
            for item in raw_img:
                if isinstance(item, str):
                    image_found = item
                    break

                if isinstance(item, dict):
                    image_found = item.get("url") or item.get("contentUrl")

                    if image_found:
                        break

            image_source = "Schema.org JSON-LD (Product.image list)"

        elif isinstance(raw_img, dict):
            image_found = (
                raw_img.get("url")
                or raw_img.get("contentUrl")
            )

            image_source = "Schema.org JSON-LD (Product.image object)"

    if not image_found:
        og_img = (
            soup.find("meta", property="og:image")
            or soup.find("meta", attrs={"name": "og:image"})
        )

        if og_img and og_img.get("content"):
            image_found = og_img["content"].strip()
            image_source = "OpenGraph Meta Tag"

    if not image_found:
        tw_img = soup.find(
            "meta",
            attrs={"name": "twitter:image"}
        )

        if tw_img and tw_img.get("content"):
            image_found = tw_img["content"].strip()
            image_source = "Twitter Card Meta Tag"

    if not image_found:
        itemprop_img = soup.find(
            attrs={"itemprop": "image"}
        )

        if itemprop_img:
            image_found = (
                itemprop_img.get("content")
                or itemprop_img.get("src")
                or itemprop_img.get("href")
            )

            if image_found:
                image_source = "HTML Microdata Image"

    if not image_found:
        img_container = (
            soup.find(
                "div",
                class_=lambda value: (
                    value
                    and "product-image" in str(value).lower()
                )
            )
            or soup.find("article")
        )

        if img_container:
            nested_img = img_container.find("img")

            if nested_img:
                image_found = (
                    nested_img.get("src")
                    or nested_img.get("data-src")
                    or nested_img.get("data-original")
                )

                if not image_found:
                    srcset = nested_img.get("srcset")

                    if srcset:
                        image_found = srcset.split(",")[0].strip().split()[0]

                if image_found:
                    image_source = "HTML Product Image Container"

    if image_found:
        full_image_url = urljoin(target_url, image_found)

        data.image_url = make_provenance(
            full_image_url,
            ExtractionStatus.AVAILABLE,
            image_source or "Metadata",
            "Extracted product image URL",
        )
    else:
        data.image_url = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "HTML & JSON-LD",
            "No public product image found",
        )

    # ---------------------------------------------------------
    # 5. PRICE AND CURRENCY
    # ---------------------------------------------------------

    price_found = None
    currency_found = None
    price_source = None
    price_derived = False

    offer = first_offer()

    if offer:
        raw_price = (
            offer.get("price")
            if offer.get("price") is not None
            else offer.get("lowPrice")
        )

        raw_currency = offer.get("priceCurrency")

        if raw_price is not None:
            price_found = str(raw_price).strip()
            price_source = "Schema.org JSON-LD (offers.price)"

        if raw_currency:
            currency_found = str(raw_currency).strip().upper()

    if not price_found:
        meta_price = (
            soup.find("meta", property="product:price:amount")
            or soup.find("meta", attrs={"name": "price"})
            or soup.find("meta", attrs={"itemprop": "price"})
        )

        if meta_price and meta_price.get("content"):
            price_found = meta_price["content"].strip()
            price_source = "Product Price Meta Tag"

    if not currency_found:
        meta_currency = (
            soup.find("meta", property="product:price:currency")
            or soup.find("meta", attrs={"itemprop": "priceCurrency"})
        )

        if meta_currency and meta_currency.get("content"):
            currency_found = meta_currency["content"].strip().upper()

    if not price_found:
        itemprop_price = soup.find(
            attrs={"itemprop": "price"}
        )

        if itemprop_price:
            content = itemprop_price.get("content")

            if content:
                price_found = content.strip()
                price_source = "HTML Microdata (itemprop=price)"

            else:
                value = clean_text(itemprop_price.get_text())

                if value:
                    price_found = value
                    price_source = "HTML Microdata Text"

    if not price_found:
        price_elem = soup.find(
            class_=lambda value: (
                value and any(
                    word in str(value).lower()
                    for word in [
                        "price_color",
                        "product-price",
                        "product__price",
                        "price--regular",
                        "offer-price",
                    ]
                )
            )
        )

        if price_elem:
            raw_text = clean_text(price_elem.get_text())

            if raw_text:
                currency_symbols = {
                    "£": "GBP",
                    "$": "USD",
                    "€": "EUR",
                    "₹": "INR",
                    "¥": "JPY",
                }

                for symbol, currency_code in currency_symbols.items():
                    if symbol in raw_text:
                        currency_found = currency_found or currency_code
                        break

                currency_words = {
                    "GBP": "GBP",
                    "USD": "USD",
                    "EUR": "EUR",
                    "INR": "INR",
                }

                for word, currency_code in currency_words.items():
                    if word.lower() in raw_text.lower():
                        currency_found = currency_found or currency_code
                        break

                # Supports Indian and international number grouping:
                # 1,299 | 12,999 | 1,29,999 | 12,34,567 | 1,299.50
                number_match = re.search(
                    r"(?<!\d)(?:\d{1,3}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?(?!\d)",
                    raw_text
                )

                if number_match:
                    price_found = number_match.group(0).replace(",", "")
                    price_source = "HTML Price Class Heuristic"
                    price_derived = True

    if price_found:
        data.price = make_provenance(
            price_found,
            ExtractionStatus.AVAILABLE,
            price_source or "HTML Metadata",
            f"Detected listed price: {price_found}",
            is_derived=price_derived,
        )
    else:
        data.price = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "HTML & JSON-LD",
            "No reliable product price found",
        )

    if currency_found:
        data.currency = make_provenance(
            currency_found,
            ExtractionStatus.AVAILABLE,
            "Schema.org / Meta Currency Tag",
            f"Currency code: {currency_found}",
        )
    else:
        data.currency = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Metadata",
            "Currency code was not explicitly specified",
        )

    # ---------------------------------------------------------
    # 6. BRAND
    # ---------------------------------------------------------

    brand_found = None
    brand_source = None

    if product_ld:
        brand_found = extract_object_name(
            product_ld.get("brand")
        )

        if brand_found:
            brand_source = "Schema.org JSON-LD (Product.brand)"

        if not brand_found:
            brand_found = extract_object_name(
                product_ld.get("manufacturer")
            )

            if brand_found:
                brand_source = "Schema.org JSON-LD (Product.manufacturer)"

    if not brand_found:
        meta_brand = (
            soup.find("meta", property="og:brand")
            or soup.find("meta", attrs={"name": "brand"})
        )

        if meta_brand and meta_brand.get("content"):
            brand_found = clean_text(meta_brand["content"])
            brand_source = "Meta Tag (brand)"

    if not brand_found:
        itemprop_brand = soup.find(
            attrs={"itemprop": "brand"}
        )

        if itemprop_brand:
            brand_found = (
                itemprop_brand.get("content")
                or clean_text(itemprop_brand.get_text())
            )

            if brand_found:
                brand_source = "HTML Microdata (brand)"

    if brand_found:
        data.brand = make_provenance(
            brand_found,
            ExtractionStatus.AVAILABLE,
            brand_source or "Metadata",
            f"Identified declared brand: {brand_found}",
        )
    else:
        data.brand = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Schema.org & Meta Tags",
            "No brand or manufacturer declared",
        )

    # ---------------------------------------------------------
    # 7. SELLER / MERCHANT
    # ---------------------------------------------------------

    seller_found = None
    seller_source = None

    seller_obj = offer.get("seller")

    if isinstance(seller_obj, dict):
        seller_found = clean_text(seller_obj.get("name"))
        seller_source = "Schema.org JSON-LD (offers.seller.name)"

    elif isinstance(seller_obj, str):
        seller_found = clean_text(seller_obj)
        seller_source = "Schema.org JSON-LD (offers.seller)"

    if not seller_found:
        meta_seller = soup.find(
            "meta",
            attrs={"name": "seller"}
        )

        if meta_seller and meta_seller.get("content"):
            seller_found = clean_text(meta_seller["content"])
            seller_source = "Meta Tag (seller)"

    if not seller_found:
        itemprop_seller = soup.find(
            attrs={"itemprop": "seller"}
        )

        if itemprop_seller:
            seller_found = (
                itemprop_seller.get("content")
                or clean_text(itemprop_seller.get_text())
            )

            if seller_found:
                seller_source = "HTML Microdata (seller)"

    # Never assume brand or page author is the seller.

    if seller_found:
        data.seller = make_provenance(
            seller_found,
            ExtractionStatus.AVAILABLE,
            seller_source or "Metadata",
            f"Declared seller or merchant: {seller_found}",
        )
    else:
        data.seller = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Schema.org & Meta Tags",
            "No explicit seller identity found",
        )

    # ---------------------------------------------------------
    # 8. RATINGS AND REVIEW COUNT
    # ---------------------------------------------------------

    rating_found = None
    reviews_found = None
    rating_source = None

    if product_ld:
        aggregate = product_ld.get("aggregateRating")

        if isinstance(aggregate, dict):
            if aggregate.get("ratingValue") is not None:
                rating_found = str(aggregate["ratingValue"])
                rating_source = (
                    "Schema.org JSON-LD "
                    "(aggregateRating.ratingValue)"
                )

            if aggregate.get("reviewCount") is not None:
                reviews_found = str(aggregate["reviewCount"])

            elif aggregate.get("ratingCount") is not None:
                reviews_found = str(aggregate["ratingCount"])

    if not rating_found:
        meta_rating = (
            soup.find(attrs={"itemprop": "ratingValue"})
            or soup.find(property="product:rating:value")
        )

        if meta_rating:
            rating_found = (
                meta_rating.get("content")
                or clean_text(meta_rating.get_text())
            )

            if rating_found:
                rating_source = "HTML Rating Metadata"

    if not reviews_found:
        meta_count = (
            soup.find(attrs={"itemprop": "reviewCount"})
            or soup.find(attrs={"itemprop": "ratingCount"})
        )

        if meta_count:
            reviews_found = (
                meta_count.get("content")
                or clean_text(meta_count.get_text())
            )

    if rating_found:
        data.rating = make_provenance(
            rating_found,
            ExtractionStatus.AVAILABLE,
            rating_source or "Metadata",
            f"Declared aggregate rating: {rating_found}",
        )
    else:
        data.rating = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Schema.org & Meta",
            "No aggregate product rating found",
        )

    if reviews_found:
        data.review_count = make_provenance(
            reviews_found,
            ExtractionStatus.AVAILABLE,
            "Schema.org & Meta Tags",
            f"Reported review count: {reviews_found}",
        )
    else:
        data.review_count = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Schema.org & Meta Tags",
            "No review count detected",
        )

    # ---------------------------------------------------------
    # 9. INDIVIDUAL CUSTOMER REVIEWS
    # ---------------------------------------------------------

    extracted_reviews: List[CustomerReviewItem] = []

    if product_ld and product_ld.get("review"):
        raw_reviews = product_ld["review"]

        review_list = (
            raw_reviews
            if isinstance(raw_reviews, list)
            else [raw_reviews]
        )

        for review in review_list:
            if not isinstance(review, dict):
                continue

            body = clean_text(
                review.get("reviewBody")
                or review.get("description")
                or ""
            )

            if not body:
                continue

            author_name = extract_object_name(
                review.get("author")
            )

            review_rating = review.get("reviewRating")

            if isinstance(review_rating, dict):
                review_rating = review_rating.get("ratingValue")

            elif not isinstance(review_rating, str):
                review_rating = review.get("ratingValue")

            extracted_reviews.append(
                CustomerReviewItem(
                    author=author_name,
                    rating=(
                        str(review_rating)
                        if review_rating is not None
                        else None
                    ),
                    headline=clean_text(
                        review.get("name")
                        or review.get("headline")
                    ),
                    body=body,
                    date=clean_text(review.get("datePublished")),
                )
            )

            if len(extracted_reviews) >= 6:
                break

    data.customer_reviews = extracted_reviews

    # ---------------------------------------------------------
    # 10. AVAILABILITY
    # ---------------------------------------------------------

    availability_found = None

    raw_availability = offer.get("availability")

    if raw_availability:
        raw_availability = str(raw_availability)

        if "InStock" in raw_availability:
            availability_found = "In Stock"

        elif "OutOfStock" in raw_availability:
            availability_found = "Out of Stock"

        elif "PreOrder" in raw_availability:
            availability_found = "Pre-Order"

        elif "BackOrder" in raw_availability:
            availability_found = "Back Order"

        else:
            availability_found = raw_availability.split("/")[-1]

    if not availability_found:
        meta_availability = soup.find(
            "meta",
            property="product:availability"
        )

        if meta_availability and meta_availability.get("content"):
            availability_found = clean_text(
                meta_availability["content"]
            )

    if not availability_found:
        availability_element = soup.find(
            class_=lambda value: (
                value and any(
                    word in str(value).lower()
                    for word in [
                        "instock",
                        "in-stock",
                        "stock-status",
                        "availability",
                    ]
                )
            )
        )

        if availability_element:
            raw_text = clean_text(
                availability_element.get_text()
            )

            if raw_text:
                if "out of stock" in raw_text.lower():
                    availability_found = "Out of Stock"

                elif "in stock" in raw_text.lower():
                    availability_found = "In Stock"

    if availability_found:
        data.availability = make_provenance(
            availability_found,
            ExtractionStatus.AVAILABLE,
            "Schema.org / Meta Availability",
            f"Declared availability: {availability_found}",
        )
    else:
        data.availability = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Schema.org & Meta",
            "Stock availability not explicitly provided",
        )

    # ---------------------------------------------------------
    # 11. PRODUCT DESCRIPTION
    # ---------------------------------------------------------

    description = None
    description_source = None

    if product_ld and product_ld.get("description"):
        description = clean_text(
            product_ld["description"]
        )
        description_source = "Schema.org JSON-LD (Product.description)"

    if not description:
        meta_description = (
            soup.find("meta", attrs={"name": "description"})
            or soup.find("meta", property="og:description")
        )

        if meta_description and meta_description.get("content"):
            description = clean_text(
                meta_description["content"]
            )
            description_source = "Meta Description Tag"

    if not description:
        tw_description = soup.find(
            "meta",
            attrs={"name": "twitter:description"}
        )

        if tw_description and tw_description.get("content"):
            description = clean_text(
                tw_description["content"]
            )
            description_source = "Twitter Description Metadata"

    if description:
        data.page_description = make_provenance(
            description,
            ExtractionStatus.AVAILABLE,
            description_source or "Metadata",
            "Extracted product description",
        )
    else:
        data.page_description = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Meta Tags",
            "No product description found",
        )

    # ---------------------------------------------------------
    # 12. PRODUCT SPECIFICATIONS
    # ---------------------------------------------------------

    specifications: List[ProductSpecification] = []

    if product_ld:
        properties = product_ld.get("additionalProperty")

        if isinstance(properties, dict):
            properties = [properties]

        if isinstance(properties, list):
            for prop in properties:
                if not isinstance(prop, dict):
                    continue

                name = clean_text(str(prop.get("name") or ""))
                value = clean_text(str(prop.get("value") or ""))

                if name and value:
                    specifications.append(
                        ProductSpecification(
                            name=name,
                            value=value,
                        )
                    )

                if len(specifications) >= 12:
                    break

    if not specifications:
        spec_table = soup.find(
            "table",
            class_=lambda value: (
                value and any(
                    word in str(value).lower()
                    for word in [
                        "spec",
                        "detail",
                        "attribute",
                    ]
                )
            )
        )

        if spec_table:
            for row in spec_table.find_all("tr"):
                columns = row.find_all(["th", "td"])

                if len(columns) < 2:
                    continue

                name = clean_text(columns[0].get_text())
                value = clean_text(columns[1].get_text())

                if name and value:
                    specifications.append(
                        ProductSpecification(
                            name=name,
                            value=value,
                        )
                    )

                if len(specifications) >= 12:
                    break

    data.specifications = specifications

    # ---------------------------------------------------------
    # 13. WARRANTY
    # ---------------------------------------------------------

    body_text = clean_text(
        soup.get_text(" ", strip=True)
    ) or ""

    warranty_match = re.search(
        r"(\d+\s*(?:year|yr|month)s?\s*(?:limited\s*)?warranty)",
        body_text,
        re.IGNORECASE,
    )

    if warranty_match:
        data.warranty = make_provenance(
            clean_text(warranty_match.group(1)),
            ExtractionStatus.AVAILABLE,
            "Page Content Detection",
            "Detected explicitly declared warranty duration",
        )
    else:
        data.warranty = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Content Scan",
            "No explicit warranty duration detected",
        )

    # ---------------------------------------------------------
    # 14. RETURN POLICY
    # ---------------------------------------------------------

    return_match = re.search(
        r"(\d+\s*[- ]day\s*(?:money[- ]back|return|refund)s?"
        r"(?:\s*policy|\s*guarantee)?)",
        body_text,
        re.IGNORECASE,
    )

    if return_match:
        data.return_policy = make_provenance(
            clean_text(return_match.group(1)),
            ExtractionStatus.AVAILABLE,
            "Page Content Detection",
            "Detected explicitly declared return policy period",
        )
    else:
        data.return_policy = make_provenance(
            None,
            ExtractionStatus.UNAVAILABLE,
            "Content Scan",
            "No explicit return policy duration detected",
        )

    return data