from urllib.parse import quote, urljoin
import requests

URL = (
    "https://www.cathaypacific.com/cx/zh_HK/membership/my-account/"
    "benefits-and-rewards/co-branded-card-benefits.model.json"
)

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}


def to_absolute_url(base_url: str, raw_url: str | None) -> str:
    if not raw_url:
        return ""
    cleaned = raw_url.strip()
    if not cleaned:
        return ""
    # Encode spaces and other unsafe characters while keeping URL structure intact
    encoded = quote(cleaned, safe=":/?#[]@!$&'()*+,;=%")
    return urljoin(base_url, encoded)


response = requests.get(URL, headers=headers, timeout=15)
response.raise_for_status()
data = response.json()

benefits = (
    data.get("structuredContent", {})
    .get("creditCardBenefits", [])
)

if not isinstance(benefits, list):
    benefits = []

for item in benefits:
    if not isinstance(item, dict):
        continue

    card_image = to_absolute_url(URL, item.get("cardImage"))
    card_image_alt = item.get("cardImageAlt", "")
    card_link = item.get("cardLink", "")

    print(f"cardImage:    {card_image}")
    print(f"cardImageAlt: {card_image_alt}")
    print(f"cardLink:     {card_link}")
    print("-" * 40)