from urllib.parse import urljoin
import requests

URL = (
    "https://www.cathaypacific.com/cx/zh_HK/membership/my-account/"
    "benefits-and-rewards/co-branded-card-benefits.model.json"
)

headers = {
    "User-Agent": "Mozilla/5.0",
    "Accept": "application/json",
}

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

    raw_image = item.get("cardImage") or ""
    card_image = urljoin(URL, raw_image) if raw_image else ""
    card_image_alt = item.get("cardImageAlt", "")
    card_link = item.get("cardLink", "")

    print(f"cardImage:    {card_image}")
    print(f"cardImageAlt: {card_image_alt}")
    print(f"cardLink:     {card_link}")
    print("-" * 40)