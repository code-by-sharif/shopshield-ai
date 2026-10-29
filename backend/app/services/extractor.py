import json
import re
from typing import Optional, Dict, Any, List, Tuple
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from backend.app.models.schemas import (
    ExtractedProductData,
    FieldProvenance,
    ExtractionStatus,
    ProductSpecification,
)

def clean_text(text: Optional[str]) -> Optional[str]:
    if not text:
        return None
    cleaned = re.sub(r"\s+", " ", text).strip()
    return cleaned if cleaned else None

def parse_json_ld_scripts(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """
    Finds and parses all JSON-LD script blocks safely.
    Handles single objects, lists, and @graph structures.
    """
    results: List[Dict[str, Any]] = []
    scripts = soup.find_all("script", type=lambda t: t and "ld+json" in t.lower())
    for s in scripts:
        if not s.string:
            continue
        try:
            data = json.loads(s.string.strip())
            if isinstance(data, list):
                results.extend(data)
            elif isinstance(data, dict):
                if "@graph" in data and isinstance(data["@graph"], list):
                    results.extend(data["@graph"])
                else:
                    results.append(data)
        except Exception:
            continue
    return results

def find_product_node_in_json_ld(nodes: List[Dict[str, Any]]) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    """
    Searches parsed JSON-LD nodes for a Product type or item.
    Returns (product_node, all_found_types).
    """
    all_types: List[str] = []
    product_node: Optional[Dict[str, Any]] = None

    for node in nodes:
        node_type = node.get("@type")
        if isinstance(node_type, str):
            all_types.append(node_type)
            if node_type.lower() == "product" and not product_node:
                product_node = node
        elif isinstance(node_type, list):
            for t in node_type:
                all_types.append(str(t))
                if str(t).lower() == "product" and not product_node:
                    product_node = node

    return product_node, all_types

def extract_product_data(html: str, target_url: str) -> ExtractedProductData:
    """
    Deterministic extraction pipeline using BeautifulSoup and Schema.org JSON-LD.
    Every field records its provenance, status, and extraction source.
    """
    soup = BeautifulSoup(html, "html.parser")
    parsed_url = urlparse(target_url)
    domain_name = parsed_url.netloc
    is_https = parsed_url.scheme.lower() == "https"

    json_ld_nodes = parse_json_ld_scripts(soup)
    product_ld, ld_types = find_product_node_in_json_ld(json_ld_nodes)

    data = ExtractedProductData()
    data.is_https = is_https
    data.raw_ld_types = ld_types
    data.has_structured_data = bool(product_ld or ld_types)

    # 1. Domain
    data.domain = FieldProvenance(
        value=domain_name,
        status=ExtractionStatus.AVAILABLE,
        source_method="URL Analysis",
        notes=f"Hostname parsed from submitted URL: {domain_name}"
    )

    # 2. Canonical URL
    canonical_link = soup.find("link", rel=lambda r: r and "canonical" in r)
    if canonical_link and canonical_link.get("href"):
        data.canonical_url = FieldProvenance(
            value=canonical_link.get("href").strip(),
            status=ExtractionStatus.AVAILABLE,
            source_method="HTML Link Tag (<link rel='canonical'>)",
            notes="Extracted canonical URL specification"
        )
    else:
        data.canonical_url = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="HTML Link Tag",
            notes="No canonical URL tag declared on the page"
        )

    # 3. Product Title
    # Strategy 1: JSON-LD Product.name
    if product_ld and product_ld.get("name"):
        title_val = clean_text(str(product_ld["name"]))
        data.title = FieldProvenance(
            value=title_val,
            status=ExtractionStatus.AVAILABLE,
            source_method="Schema.org JSON-LD (Product.name)",
            notes="Extracted directly from structured schema markup"
        )
    # Strategy 2: OpenGraph og:title
    if data.title.status != ExtractionStatus.AVAILABLE:
        og_title = soup.find("meta", property="og:title") or soup.find("meta", attrs={"name": "og:title"})
        if og_title and og_title.get("content"):
            title_val = clean_text(og_title["content"])
            data.title = FieldProvenance(
                value=title_val,
                status=ExtractionStatus.AVAILABLE,
                source_method="OpenGraph Meta Tag (og:title)",
                notes="Extracted from social metadata"
            )
    # Strategy 3: Twitter title
    if data.title.status != ExtractionStatus.AVAILABLE:
        tw_title = soup.find("meta", attrs={"name": "twitter:title"})
        if tw_title and tw_title.get("content"):
            title_val = clean_text(tw_title["content"])
            data.title = FieldProvenance(
                value=title_val,
                status=ExtractionStatus.AVAILABLE,
                source_method="Twitter Card Meta Tag (twitter:title)",
                notes="Extracted from Twitter card metadata"
            )
    # Strategy 4: Document <title> or <h1>
    if data.title.status != ExtractionStatus.AVAILABLE:
        h1_tag = soup.find("h1")
        if h1_tag and clean_text(h1_tag.get_text()):
            data.title = FieldProvenance(
                value=clean_text(h1_tag.get_text()),
                status=ExtractionStatus.AVAILABLE,
                source_method="HTML Main Heading (<h1>)",
                notes="Extracted from top-level heading element"
            )
        elif soup.title and clean_text(soup.title.get_text()):
            data.title = FieldProvenance(
                value=clean_text(soup.title.get_text()),
                status=ExtractionStatus.AVAILABLE,
                source_method="HTML Document Title (<title>)",
                notes="Extracted from page document title element"
            )
        else:
            data.title = FieldProvenance(
                value=None,
                status=ExtractionStatus.UNAVAILABLE,
                source_method="All Extraction Methods",
                notes="Could not extract product title from metadata or headings"
            )

    # 4. Product Image
    image_found = None
    image_source = None
    if product_ld and "image" in product_ld:
        raw_img = product_ld["image"]
        if isinstance(raw_img, str):
            image_found = raw_img
            image_source = "Schema.org JSON-LD (Product.image)"
        elif isinstance(raw_img, list) and len(raw_img) > 0:
            first_item = raw_img[0]
            if isinstance(first_item, str):
                image_found = first_item
            elif isinstance(first_item, dict) and first_item.get("url"):
                image_found = first_item.get("url")
            image_source = "Schema.org JSON-LD (Product.image list)"
        elif isinstance(raw_img, dict) and raw_img.get("url"):
            image_found = raw_img["url"]
            image_source = "Schema.org JSON-LD (Product.image.url)"

    if not image_found:
        og_img = soup.find("meta", property="og:image") or soup.find("meta", attrs={"name": "og:image"})
        if og_img and og_img.get("content"):
            image_found = og_img["content"].strip()
            image_source = "OpenGraph Meta Tag (og:image)"

    if not image_found:
        tw_img = soup.find("meta", attrs={"name": "twitter:image"})
        if tw_img and tw_img.get("content"):
            image_found = tw_img["content"].strip()
            image_source = "Twitter Card Meta Tag (twitter:image)"

    if not image_found:
        itemprop_img = soup.find("img", attrs={"itemprop": "image"})
        if itemprop_img and itemprop_img.get("src"):
            image_found = itemprop_img["src"].strip()
            image_source = "Microdata Image (itemprop='image')"

    if not image_found:
        img_container = (
            soup.find("div", class_=lambda c: c and "item" in c and "active" in c) or
            soup.find("div", class_=lambda c: c and "product-image" in str(c).lower()) or
            soup.find("article")
        )
        if img_container:
            nested_img = img_container.find("img")
            if nested_img and nested_img.get("src"):
                image_found = nested_img["src"].strip()
                image_source = "HTML Product Image Container"

    if image_found:
        # Resolve relative URLs
        full_image_url = urljoin(target_url, image_found)
        data.image_url = FieldProvenance(
            value=full_image_url,
            status=ExtractionStatus.AVAILABLE,
            source_method=image_source or "Metadata",
            notes="Extracted verified product image link"
        )
    else:
        data.image_url = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="HTML & JSON-LD",
            notes="No public product image link declared in page metadata"
        )

    # 5. Price and Currency
    price_found = None
    currency_found = None
    price_source = None

    if product_ld and "offers" in product_ld:
        offers = product_ld["offers"]
        target_offer = None
        if isinstance(offers, list) and len(offers) > 0 and isinstance(offers[0], dict):
            target_offer = offers[0]
        elif isinstance(offers, dict):
            target_offer = offers

        if target_offer:
            raw_p = target_offer.get("price") or target_offer.get("lowPrice")
            raw_c = target_offer.get("priceCurrency")
            if raw_p is not None:
                price_found = str(raw_p)
                price_source = "Schema.org JSON-LD (offers.price)"
            if raw_c:
                currency_found = str(raw_c).upper()

    if not price_found:
        meta_price = (
            soup.find("meta", property="product:price:amount") or
            soup.find("meta", attrs={"name": "price"}) or
            soup.find("meta", attrs={"itemprop": "price"})
        )
        if meta_price and meta_price.get("content"):
            price_found = meta_price["content"].strip()
            price_source = "Meta Tag (product:price:amount / itemprop:price)"

    if not currency_found:
        meta_curr = (
            soup.find("meta", property="product:price:currency") or
            soup.find("meta", attrs={"itemprop": "priceCurrency"})
        )
        if meta_curr and meta_curr.get("content"):
            currency_found = meta_curr["content"].strip().upper()

    if not price_found:
        itemprop_price = soup.find(attrs={"itemprop": "price"})
        if itemprop_price:
            content_attr = itemprop_price.get("content")
            if content_attr:
                price_found = content_attr.strip()
                price_source = "Microdata Attribute (itemprop='price')"
            elif itemprop_price.get_text():
                price_found = clean_text(itemprop_price.get_text())
                price_source = "Microdata Element Text (itemprop='price')"

    if not price_found:
        price_elem = soup.find(class_=lambda c: c and any(w in str(c).lower() for w in ["price_color", "product-price", "product__price", "price--regular", "offer-price"]))
        if price_elem and clean_text(price_elem.get_text()):
            raw_text = clean_text(price_elem.get_text())
            if "£" in raw_text or "gbp" in raw_text.lower():
                currency_found = currency_found or "GBP"
            elif "$" in raw_text or "usd" in raw_text.lower():
                currency_found = currency_found or "USD"
            elif "€" in raw_text or "eur" in raw_text.lower():
                currency_found = currency_found or "EUR"
            elif "₹" in raw_text or "inr" in raw_text.lower():
                currency_found = currency_found or "INR"

            num_match = re.search(r"\d+(?:[.,]\d{2})?", raw_text)
            if num_match:
                price_found = num_match.group(0)
                price_source = "HTML Class Heuristic (price_color / product-price)"

    if price_found:
        data.price = FieldProvenance(
            value=price_found,
            status=ExtractionStatus.AVAILABLE,
            source_method=price_source or "HTML Metadata",
            notes=f"Detected price value: {price_found}"
        )
    else:
        data.price = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="HTML & JSON-LD",
            notes="No price attribute or structured price tag found"
        )

    if currency_found:
        data.currency = FieldProvenance(
            value=currency_found,
            status=ExtractionStatus.AVAILABLE,
            source_method="Schema.org / Meta Currency Tag",
            notes=f"Currency: {currency_found}"
        )
    else:
        data.currency = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Metadata",
            notes="Currency code was not explicitly specified"
        )

    # 6. Brand
    brand_found = None
    brand_source = None
    if product_ld:
        brand_obj = product_ld.get("brand")
        if isinstance(brand_obj, dict) and brand_obj.get("name"):
            brand_found = str(brand_obj["name"])
            brand_source = "Schema.org JSON-LD (Product.brand.name)"
        elif isinstance(brand_obj, str):
            brand_found = brand_obj
            brand_source = "Schema.org JSON-LD (Product.brand)"
        elif product_ld.get("manufacturer"):
            mfg_obj = product_ld.get("manufacturer")
            if isinstance(mfg_obj, dict) and mfg_obj.get("name"):
                brand_found = str(mfg_obj["name"])
                brand_source = "Schema.org JSON-LD (Product.manufacturer.name)"
            elif isinstance(mfg_obj, str):
                brand_found = mfg_obj
                brand_source = "Schema.org JSON-LD (Product.manufacturer)"

    if not brand_found:
        meta_brand = soup.find("meta", property="og:brand") or soup.find("meta", attrs={"name": "brand"})
        if meta_brand and meta_brand.get("content"):
            brand_found = clean_text(meta_brand["content"])
            brand_source = "Meta Tag (og:brand / brand)"

    if not brand_found:
        itemprop_brand = soup.find(attrs={"itemprop": "brand"})
        if itemprop_brand and itemprop_brand.get_text():
            brand_found = clean_text(itemprop_brand.get_text())
            brand_source = "Microdata (itemprop='brand')"

    if brand_found:
        data.brand = FieldProvenance(
            value=brand_found,
            status=ExtractionStatus.AVAILABLE,
            source_method=brand_source or "Metadata",
            notes=f"Identified product brand: {brand_found}"
        )
    else:
        data.brand = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Schema.org & Meta Tags",
            notes="No brand or manufacturer declared in page metadata"
        )

    # 7. Seller / Merchant (distinguished from brand)
    seller_found = None
    seller_source = None

    if product_ld and "offers" in product_ld:
        offers = product_ld["offers"]
        target_offer = offers[0] if isinstance(offers, list) and len(offers) > 0 else (offers if isinstance(offers, dict) else {})
        if isinstance(target_offer, dict):
            seller_obj = target_offer.get("seller")
            if isinstance(seller_obj, dict) and seller_obj.get("name"):
                seller_found = str(seller_obj["name"])
                seller_source = "Schema.org JSON-LD (offers.seller.name)"
            elif isinstance(seller_obj, str):
                seller_found = seller_obj
                seller_source = "Schema.org JSON-LD (offers.seller)"

    if not seller_found:
        meta_seller = soup.find("meta", attrs={"name": "author"}) or soup.find("meta", attrs={"name": "seller"})
        if meta_seller and meta_seller.get("content"):
            seller_found = clean_text(meta_seller["content"])
            seller_source = "Meta Tag (author / seller)"

    if not seller_found:
        itemprop_seller = soup.find(attrs={"itemprop": "seller"})
        if itemprop_seller and itemprop_seller.get_text():
            seller_found = clean_text(itemprop_seller.get_text())
            seller_source = "Microdata (itemprop='seller')"

    # Fallback to Brand if seller is not distinct
    if not seller_found and brand_found:
        seller_found = brand_found
        seller_source = f"Direct Brand Storefront ({brand_found})"

    if seller_found:
        data.seller = FieldProvenance(
            value=seller_found,
            status=ExtractionStatus.AVAILABLE,
            source_method=seller_source or "Metadata",
            notes=f"Identified seller / merchant: {seller_found}"
        )
    else:
        data.seller = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Schema.org & Meta Tags",
            notes="No explicit merchant or vendor tag detected in page markup"
        )

    # 8. Ratings & Review Count
    rating_found = None
    reviews_found = None
    rating_source = None

    if product_ld and "aggregateRating" in product_ld and isinstance(product_ld["aggregateRating"], dict):
        agg = product_ld["aggregateRating"]
        if agg.get("ratingValue") is not None:
            rating_found = str(agg.get("ratingValue"))
            rating_source = "Schema.org JSON-LD (aggregateRating.ratingValue)"
        if agg.get("reviewCount") is not None:
            reviews_found = str(agg.get("reviewCount"))
        elif agg.get("ratingCount") is not None:
            reviews_found = str(agg.get("ratingCount"))

    if not rating_found:
        meta_rating = soup.find("meta", attrs={"itemprop": "ratingValue"}) or soup.find("meta", property="product:rating:value")
        if meta_rating and meta_rating.get("content"):
            rating_found = meta_rating["content"].strip()
            rating_source = "Meta Tag (itemprop:ratingValue)"

    if not reviews_found:
        meta_count = soup.find("meta", attrs={"itemprop": "reviewCount"}) or soup.find("meta", attrs={"itemprop": "ratingCount"})
        if meta_count and meta_count.get("content"):
            reviews_found = meta_count["content"].strip()

    if rating_found:
        data.rating = FieldProvenance(
            value=rating_found,
            status=ExtractionStatus.AVAILABLE,
            source_method=rating_source or "Metadata",
            notes=f"Aggregate rating value: {rating_found}"
        )
    else:
        data.rating = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Schema.org & Meta",
            notes="No aggregate rating value found in page markup"
        )

    if reviews_found:
        data.review_count = FieldProvenance(
            value=reviews_found,
            status=ExtractionStatus.AVAILABLE,
            source_method="Schema.org & Meta Tags",
            notes=f"Number of verified reviews: {reviews_found}"
        )
    else:
        data.review_count = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Schema.org & Meta Tags",
            notes="No review count detected in page markup"
        )

    # 9. Availability
    avail_found = None
    if product_ld and "offers" in product_ld:
        offers = product_ld["offers"]
        target_offer = offers[0] if isinstance(offers, list) and len(offers) > 0 else (offers if isinstance(offers, dict) else {})
        if isinstance(target_offer, dict) and target_offer.get("availability"):
            raw_avail = str(target_offer["availability"])
            if "InStock" in raw_avail:
                avail_found = "In Stock"
            elif "OutOfStock" in raw_avail:
                avail_found = "Out of Stock"
            elif "PreOrder" in raw_avail:
                avail_found = "Pre-Order"
            else:
                avail_found = raw_avail.split("/")[-1]

    if not avail_found:
        meta_avail = soup.find("meta", property="product:availability")
        if meta_avail and meta_avail.get("content"):
            avail_found = clean_text(meta_avail["content"])

    if not avail_found:
        avail_elem = soup.find(class_=lambda c: c and any(w in str(c).lower() for w in ["instock", "in-stock", "stock-status", "availability"]))
        if avail_elem and clean_text(avail_elem.get_text()):
            raw_av = clean_text(avail_elem.get_text())
            if "in stock" in raw_av.lower():
                avail_found = "In Stock"
            elif "out of stock" in raw_av.lower():
                avail_found = "Out of Stock"
            else:
                avail_found = raw_av

    if avail_found:
        data.availability = FieldProvenance(
            value=avail_found,
            status=ExtractionStatus.AVAILABLE,
            source_method="Schema.org / Meta Availability",
            notes=f"Stock availability: {avail_found}"
        )
    else:
        data.availability = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Schema.org & Meta",
            notes="Stock status not explicitly provided in metadata"
        )

    # 10. Description
    desc_val = None
    if product_ld and product_ld.get("description"):
        desc_val = clean_text(str(product_ld["description"]))

    if not desc_val:
        meta_desc = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", property="og:description")
        if meta_desc and meta_desc.get("content"):
            desc_val = clean_text(meta_desc["content"])

    if desc_val:
        data.page_description = FieldProvenance(
            value=desc_val,
            status=ExtractionStatus.AVAILABLE,
            source_method="Meta Description Tag",
            notes="Page summary extracted from meta description"
        )
    else:
        data.page_description = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Meta Tags",
            notes="No meta description provided"
        )

    # 11. Specifications (from JSON-LD additionalProperty or HTML table)
    specs: List[ProductSpecification] = []
    if product_ld and "additionalProperty" in product_ld:
        props = product_ld["additionalProperty"]
        if isinstance(props, list):
            for p in props:
                if isinstance(p, dict) and p.get("name") and p.get("value"):
                    specs.append(ProductSpecification(
                        name=clean_text(str(p["name"])) or "Attribute",
                        value=clean_text(str(p["value"])) or ""
                    ))
                    if len(specs) >= 12:
                        break

    if not specs:
        # Check standard specs table
        spec_table = soup.find("table", class_=lambda c: c and any(w in c.lower() for w in ["spec", "detail", "attribute"]))
        if spec_table:
            rows = spec_table.find_all("tr")
            for r in rows:
                cols = r.find_all(["th", "td"])
                if len(cols) >= 2:
                    k = clean_text(cols[0].get_text())
                    v = clean_text(cols[1].get_text())
                    if k and v:
                        specs.append(ProductSpecification(name=k, value=v))
                        if len(specs) >= 12:
                            break

    data.specifications = specs

    # 12. Warranty & Return Policy Signals
    body_text = soup.get_text() if soup else ""

    warranty_match = re.search(r"(\d+\s*(?:year|yr|month)s?\s*(?:limited\s*)?warranty)", body_text, re.IGNORECASE)
    if warranty_match:
        data.warranty = FieldProvenance(
            value=clean_text(warranty_match.group(1)),
            status=ExtractionStatus.AVAILABLE,
            source_method="Page Content Detection",
            notes="Detected declared warranty term"
        )
    else:
        data.warranty = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Content Scan",
            notes="No explicit warranty duration detected in public page text"
        )

    return_match = re.search(r"(\d+\s*[- ]day\s*(?:money[- ]back|return|refund)s?(?:\s*policy|\s*guarantee)?)", body_text, re.IGNORECASE)
    if return_match:
        data.return_policy = FieldProvenance(
            value=clean_text(return_match.group(1)),
            status=ExtractionStatus.AVAILABLE,
            source_method="Page Content Detection",
            notes="Detected return policy period"
        )
    else:
        data.return_policy = FieldProvenance(
            value=None,
            status=ExtractionStatus.UNAVAILABLE,
            source_method="Content Scan",
            notes="No explicit return policy window detected in public page text"
        )

    return data
