import html
from pathlib import Path
from urllib.parse import quote, urljoin
import requests

URL = (
    "https://www.cathaypacific.com/cx/zh_HK/membership/my-account/"
    "benefits-and-rewards/co-branded-card-benefits.model.json"
)
OUTPUT_HTML = Path("cathay_credit_card_benefits.html")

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
    # Encode spaces and unsafe characters while keeping URL structure intact
    encoded = quote(cleaned, safe=":/?#[]@!$&'()*+,;=%")
    return urljoin(base_url, encoded)


def build_html(cards: list[dict[str, str]], source_url: str) -> str:
    card_blocks = []
    for idx, card in enumerate(cards, start=1):
        img_url = html.escape(card["cardImage"], quote=True)
        alt_text = html.escape(card["cardImageAlt"] or f"Card {idx}", quote=True)
        display_alt = html.escape(card["cardImageAlt"] or "No alt text provided")
        link_url = html.escape(card["cardLink"], quote=True)

        image_html = (
            f'<img src="{img_url}" alt="{alt_text}" loading="lazy" '
            f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';">'
            f'<div class="img-fallback" style="display:none;">Image unavailable</div>'
            if img_url
            else '<div class="img-fallback">No image URL</div>'
        )

        link_html = (
            f'<a class="btn" href="{link_url}" target="_blank" rel="noopener noreferrer">Open Card Link ↗</a>'
            if link_url
            else '<span class="btn disabled">No Link Available</span>'
        )

        card_blocks.append(f"""
        <article class="card">
          <div class="card-media">
            {image_html}
          </div>
          <div class="card-body">
            <span class="badge">Card #{idx}</span>
            <h2 class="card-title">{display_alt}</h2>
            <div class="meta">
              <div class="meta-row">
                <span class="label">Image URL</span>
                <a class="url" href="{img_url}" target="_blank" rel="noopener noreferrer">{img_url or "—"}</a>
              </div>
              <div class="meta-row">
                <span class="label">Card Link</span>
                <a class="url" href="{link_url}" target="_blank" rel="noopener noreferrer">{link_url or "—"}</a>
              </div>
            </div>
            <div class="card-footer">
              {link_html}
            </div>
          </div>
        </article>
        """)

    empty_state = (
        '<div class="empty">No credit card benefit items found in the response.</div>'
        if not card_blocks
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cathay Pacific Co-Branded Card Benefits</title>
  <style>
    :root {{
      --bg: #f4f6f8;
      --surface: #ffffff;
      --primary: #006564;
      --primary-dark: #004c4b;
      --accent: #8c6d46;
      --text: #1c252c;
      --muted: #5c6b73;
      --border: #dfe5e8;
      --shadow: 0 8px 24px rgba(0, 40, 40, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, var(--primary-dark), var(--primary));
      color: #fff;
      padding: 2.5rem 1.5rem;
    }}
    .container {{
      max-width: 1180px;
      margin: 0 auto;
    }}
    header h1 {{
      margin: 0 0 0.4rem;
      font-size: 1.75rem;
      font-weight: 600;
    }}
    header p {{
      margin: 0;
      opacity: 0.88;
      font-size: 0.95rem;
      word-break: break-all;
    }}
    main {{
      padding: 2rem 1.5rem 3rem;
    }}
    .summary {{
      margin-bottom: 1.5rem;
      font-size: 0.95rem;
      color: var(--muted);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 1.5rem;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      overflow: hidden;
      box-shadow: var(--shadow);
      display: flex;
      flex-direction: column;
      transition: transform 0.18s ease, box-shadow 0.18s ease;
    }}
    .card:hover {{
      transform: translateY(-3px);
      box-shadow: 0 12px 28px rgba(0, 40, 40, 0.12);
    }}
    .card-media {{
      background: linear-gradient(180deg, #eef3f3 0%, #e4ecec 100%);
      height: 190px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1.25rem;
      border-bottom: 1px solid var(--border);
    }}
    .card-media img {{
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      border-radius: 8px;
    }}
    .img-fallback {{
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      font-size: 0.9rem;
      border: 1px dashed #bcc7cc;
      border-radius: 8px;
    }}
    .card-body {{
      padding: 1.25rem;
      display: flex;
      flex-direction: column;
      flex: 1;
    }}
    .badge {{
      align-self: flex-start;
      background: rgba(0, 101, 100, 0.1);
      color: var(--primary);
      font-size: 0.75rem;
      font-weight: 600;
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
      margin-bottom: 0.6rem;
    }}
    .card-title {{
      margin: 0 0 1rem;
      font-size: 1.1rem;
      font-weight: 600;
    }}
    .meta {{
      display: flex;
      flex-direction: column;
      gap: 0.65rem;
      margin-bottom: 1.25rem;
      font-size: 0.82rem;
    }}
    .meta-row {{
      display: flex;
      flex-direction: column;
    }}
    .label {{
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      font-size: 0.7rem;
      letter-spacing: 0.04em;
    }}
    .url {{
      color: var(--primary);
      text-decoration: none;
      word-break: break-all;
    }}
    .url:hover {{
      text-decoration: underline;
    }}
    .card-footer {{
      margin-top: auto;
    }}
    .btn {{
      display: inline-block;
      width: 100%;
      text-align: center;
      padding: 0.65rem 1rem;
      background: var(--primary);
      color: #fff;
      text-decoration: none;
      border-radius: 8px;
      font-weight: 500;
      font-size: 0.9rem;
      transition: background 0.15s ease;
    }}
    .btn:hover {{
      background: var(--primary-dark);
    }}
    .btn.disabled {{
      background: #cbd4d8;
      color: #5c6b73;
      pointer-events: none;
    }}
    .empty {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 2rem;
      text-align: center;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <h1>Co-Branded Credit Card Benefits</h1>
      <p>Source: {html.escape(source_url)}</p>
    </div>
  </header>
  <main class="container">
    <div class="summary">Total cards found: <strong>{len(cards)}</strong></div>
    {empty_state}
    <section class="grid">
      {''.join(card_blocks)}
    </section>
  </main>
</body>
</html>
"""


def main() -> None:
    response = requests.get(URL, headers=headers, timeout=15)
    response.raise_for_status()
    data = response.json()

    benefits = (
        data.get("structuredContent", {})
        .get("creditCardBenefits", [])
    )

    if not isinstance(benefits, list):
        benefits = []

    cards: list[dict[str, str]] = []
    for item in benefits:
        if not isinstance(item, dict):
            continue

        cards.append({
            "cardImage": to_absolute_url(URL, item.get("cardImage")),
            "cardImageAlt": str(item.get("cardImageAlt") or ""),
            "cardLink": to_absolute_url(URL, item.get("cardLink")),
        })

    html_content = build_html(cards, URL)
    OUTPUT_HTML.write_text(html_content, encoding="utf-8")
    print(f"Generated {OUTPUT_HTML.resolve()} ({len(cards)} cards)")


if __name__ == "__main__":
    main()