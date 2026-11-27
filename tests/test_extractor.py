import pytest
from backend.app.services.extractor import extract_product_data
from backend.app.models.schemas import ExtractionStatus

SAMPLE_JSON_LD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Wireless Noise Cancelling Headphones - AudioStore</title>
    <link rel="canonical" href="https://example.com/products/headphones-pro" />
    <script type="application/ld+json">
    {
      "@context": "https://schema.org/",
      "@type": "Product",
      "name": "Wireless Pro Headphones",
      "image": "https://example.com/photos/1x1/photo.jpg",
      "description": "Premium active noise cancellation over-ear headphones with 1 Year Warranty.",
      "brand": {
        "@type": "Brand",
        "name": "SoundWave Audio"
      },
      "additionalProperty": [
        {
          "@type": "PropertyValue",
          "name": "Connectivity",
          "value": "Bluetooth 5.3"
        },
        {
          "@type": "PropertyValue",
          "name": "Battery Life",
          "value": "40 Hours"
        }
      ],
      "aggregateRating": {
        "@type": "AggregateRating",
        "ratingValue": "4.6",
        "reviewCount": "128"
      },
      "offers": {
        "@type": "Offer",
        "priceCurrency": "USD",
        "price": "199.99",
        "availability": "https://schema.org/InStock",
        "seller": {
          "@type": "Organization",
          "name": "Official Audio Direct"
        }
      }
    }
    </script>
</head>
<body>
    <h1>Wireless Pro Headphones</h1>
    <p>Enjoy our 30-day money-back guarantee and 1 Year Warranty on all audio equipment.</p>
</body>
</html>
"""

SAMPLE_OPENGRAPH_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Vintage Leather Jacket | UrbanStyle</title>
    <meta property="og:title" content="Vintage Distressed Leather Jacket" />
    <meta property="og:image" content="https://store.example.com/images/jacket.jpg" />
    <meta property="product:price:amount" content="149.50" />
    <meta property="product:price:currency" content="USD" />
    <meta property="og:brand" content="Urban Craft Co." />
    <meta name="description" content="Handcrafted genuine leather motorcycle jacket." />
</head>
<body>
    <h1>Vintage Distressed Leather Jacket</h1>
</body>
</html>
"""

SAMPLE_EMPTY_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Just a Blog Post</title>
</head>
<body>
    <p>This is a plain personal blog without any e-commerce tags.</p>
</body>
</html>
"""

def test_extract_product_from_json_ld():
    data = extract_product_data(SAMPLE_JSON_LD_HTML, "https://example.com/products/headphones-pro")
    
    assert data.title.status == ExtractionStatus.AVAILABLE
    assert data.title.value == "Wireless Pro Headphones"
    assert "JSON-LD" in data.title.source_method

    assert data.image_url.status == ExtractionStatus.AVAILABLE
    assert data.image_url.value == "https://example.com/photos/1x1/photo.jpg"

    assert data.brand.status == ExtractionStatus.AVAILABLE
    assert data.brand.value == "SoundWave Audio"

    assert data.price.status == ExtractionStatus.AVAILABLE
    assert data.price.value == "199.99"

    assert data.currency.status == ExtractionStatus.AVAILABLE
    assert data.currency.value == "USD"

    assert data.seller.status == ExtractionStatus.AVAILABLE
    assert data.seller.value in ("SoundWave Audio", "Official Audio Direct")

    assert data.rating.status == ExtractionStatus.AVAILABLE
    assert data.rating.value == "4.6"

    assert data.review_count.status == ExtractionStatus.AVAILABLE
    assert data.review_count.value == "128"

    assert data.availability.status == ExtractionStatus.AVAILABLE
    assert data.availability.value == "In Stock"

    assert len(data.specifications) == 2
    assert data.specifications[0].name == "Connectivity"
    assert data.specifications[0].value == "Bluetooth 5.3"

    assert data.warranty.status == ExtractionStatus.AVAILABLE
    assert "warranty" in data.warranty.value.lower()

    assert data.return_policy.status == ExtractionStatus.AVAILABLE
    assert "30-day" in data.return_policy.value.lower()

    assert data.is_https is True
    assert data.has_structured_data is True

def test_extract_product_from_opengraph():
    data = extract_product_data(SAMPLE_OPENGRAPH_HTML, "https://store.example.com/jacket")

    assert data.title.status == ExtractionStatus.AVAILABLE
    assert data.title.value == "Vintage Distressed Leather Jacket"

    assert data.image_url.status == ExtractionStatus.AVAILABLE
    assert data.image_url.value == "https://store.example.com/images/jacket.jpg"

    assert data.price.status == ExtractionStatus.AVAILABLE
    assert data.price.value == "149.50"

    assert data.currency.status == ExtractionStatus.AVAILABLE
    assert data.currency.value == "USD"

    assert data.brand.status == ExtractionStatus.AVAILABLE
    assert data.brand.value == "Urban Craft Co."

    # Reviews were not present in OpenGraph sample
    assert data.rating.status == ExtractionStatus.UNAVAILABLE
    assert data.review_count.status == ExtractionStatus.UNAVAILABLE

def test_extract_from_bare_html():
    data = extract_product_data(SAMPLE_EMPTY_HTML, "https://myblog.com/post")

    assert data.price.status == ExtractionStatus.UNAVAILABLE
    assert data.seller.status == ExtractionStatus.UNAVAILABLE
    assert data.rating.status == ExtractionStatus.UNAVAILABLE
    assert data.review_count.status == ExtractionStatus.UNAVAILABLE
    assert data.image_url.status == ExtractionStatus.UNAVAILABLE
    assert len(data.specifications) == 0
    assert data.has_structured_data is False
def test_ignores_generic_heading_and_uses_document_title():
    html = """
    <html>
        <head>
            <title>Samsung Galaxy S25 256GB | Example Store</title>
        </head>
        <body>
            <h1>Add to your order</h1>
        </body>
    </html>
    """

    result = extract_product_data(
        html,
        "https://example.com/product"
    )

    assert result.title.value == "Samsung Galaxy S25 256GB | Example Store"


def test_extracts_indian_price_with_standard_comma_format():
    html = """
    <html>
        <body>
            <div class="product-price">₹12,999</div>
        </body>
    </html>
    """

    result = extract_product_data(
        html,
        "https://example.com/product"
    )

    assert result.price.value == "12999"
    assert result.currency.value == "INR"


def test_extracts_indian_price_with_lakh_format():
    html = """
    <html>
        <body>
            <div class="product-price">₹1,29,999</div>
        </body>
    </html>
    """

    result = extract_product_data(
        html,
        "https://example.com/product"
    )

    assert result.price.value == "129999"
    assert result.currency.value == "INR"