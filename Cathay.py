from collections import defaultdict
import html
from pathlib import Path
from urllib.parse import quote, urldefrag, urljoin, urlparse
import requests

URL = (
    "https://www.cathaypacific.com/cx/zh_HK/membership/my-account/"
    "benefits-and-rewards/co-branded-card-benefits.model.json"
)
OUTPUT_HTML = Path("index.html")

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


def get_group_url(abs_url: str) -> str:
    """Normalize a URL for grouping by stripping fragment anchors (e.g. #t0, #t1)."""
    if not abs_url:
        return ""
    base, _ = urldefrag(abs_url)
    return base


def get_group_display_name(group_url: str, items: list[dict]) -> str:
    """Derive a clean bank/partner group heading from the base URL slug and issuer/country metadata."""
    issuers = sorted({i["cardIssuer"] for i in items if i["cardIssuer"]})
    countries = sorted({i["country"] for i in items if i["country"]})

    slug_title = ""
    if group_url:
        path = urlparse(group_url).path.rstrip("/")
        last_segment = path.split("/")[-1] if path else ""
        if last_segment.endswith(".html"):
            last_segment = last_segment[:-5]
        if last_segment:
            slug_title = last_segment.replace("-", " ").title()

    prefix_parts = []
    if countries:
        prefix_parts.append("/".join(countries))
    if issuers:
        prefix_parts.append("/".join(issuers))
    prefix = " · ".join(prefix_parts)

    if prefix and slug_title:
        return f"[{prefix}] {slug_title}"
    return slug_title or prefix or "Other / Unlinked Cards"


def build_html(grouped_cards: dict[str, list[dict]], source_url: str) -> str:
    total_cards = sum(len(items) for items in grouped_cards.values())
    total_groups = len(grouped_cards)

    nav_pills = []
    group_sections = []

    for group_idx, (group_url, items) in enumerate(grouped_cards.items(), start=1):
        group_id = f"group-{group_idx}"
        group_title = get_group_display_name(group_url, items)
        esc_group_title = html.escape(group_title)
        esc_group_link = html.escape(group_url, quote=True)

        nav_pills.append(
            f'<a class="nav-pill" href="#{group_id}">'
            f'{esc_group_title} <span class="pill-count">{len(items)}</span>'
            f"</a>"
        )

        card_blocks = []
        for idx, card in enumerate(items, start=1):
            img_url = html.escape(card["cardImage"], quote=True)
            card_link = html.escape(card["cardLink"], quote=True)
            title = card["cardTitle"] or card["cardImageAlt"] or f"Card #{idx}"
            alt_text = html.escape(card["cardImageAlt"] or title, quote=True)
            esc_title = html.escape(title)
            esc_alt = html.escape(card["cardImageAlt"] or "—")

            _, fragment = urldefrag(card["cardLink"])

            meta_tags = [
                t
                for t in (
                    card["country"],
                    card["cardIssuer"],
                    card["cardAssociation"],
                    card["cardType"],
                )
                if t
            ]
            tags_html = "".join(
                f'<span class="tag">{html.escape(t)}</span>' for t in meta_tags
            )
            if fragment:
                tags_html += f'<span class="tag tag-anchor">#{html.escape(fragment)}</span>'
            if card["defaultRecommend"]:
                tags_html += '<span class="tag tag-rec">Recommended</span>'

            earn_rows = []
            if card["baseLabel"] or card["baseDescription"]:
                earn_rows.append(
                    f'<div class="earn-box">'
                    f'<div class="earn-rate">{html.escape(card["baseLabel"])}</div>'
                    f'<div class="earn-desc">{html.escape(card["baseDescription"])}</div>'
                    f"</div>"
                )
            if card["acceleratedLabel"] or card["acceleratedDescription"]:
                earn_rows.append(
                    f'<div class="earn-box">'
                    f'<div class="earn-rate">{html.escape(card["acceleratedLabel"])}</div>'
                    f'<div class="earn-desc">{html.escape(card["acceleratedDescription"])}</div>'
                    f"</div>"
                )
            earn_html = (
                f'<div class="earn-grid">{"".join(earn_rows)}</div>'
                if earn_rows
                else ""
            )

            image_html = (
                f'<img src="{img_url}" alt="{alt_text}" loading="lazy" '
                f'onerror="this.style.display=\'none\';this.nextElementSibling.style.display=\'flex\';">'
                f'<div class="img-fallback" style="display:none;">Image unavailable</div>'
                if img_url
                else '<div class="img-fallback">No image URL</div>'
            )

            card_link_row = (
                f'<div class="meta-row">'
                f'<span class="label">Direct Card Link</span>'
                f'<a class="url" href="{card_link}" target="_blank" rel="noopener noreferrer">{card_link}</a>'
                f"</div>"
                if card["cardLink"] and card["cardLink"] != group_url
                else ""
            )

            card_blocks.append(f"""
            <article class="card">
              <div class="card-media">
                {image_html}
              </div>
              <div class="card-body">
                <div class="tags">{tags_html}</div>
                <h3 class="card-title">{esc_title}</h3>
                {earn_html}
                <div class="meta">
                  <div class="meta-row">
                    <span class="label">Alt Text</span>
                    <span class="value">{esc_alt}</span>
                  </div>
                  {card_link_row}
                  <div class="meta-row">
                    <span class="label">Image URL</span>
                    <a class="url" href="{img_url}" target="_blank" rel="noopener noreferrer">{img_url or "—"}</a>
                  </div>
                </div>
              </div>
            </article>
            """)

        group_link_html = (
            f'<a class="group-btn" href="{esc_group_link}" target="_blank" rel="noopener noreferrer">'
            f"Open Bank / Partner Page ↗</a>"
            if group_url
            else '<span class="group-btn disabled">No Card Link</span>'
        )

        group_subtitle_html = (
            f'<a class="group-url" href="{esc_group_link}" target="_blank" rel="noopener noreferrer">{esc_group_link}</a>'
            if group_url
            else '<span class="group-url muted">No URL specified</span>'
        )

        group_sections.append(f"""
        <section class="group-section" id="{group_id}">
          <div class="group-header">
            <div class="group-info">
              <div class="group-title-row">
                <h2>{esc_group_title}</h2>
                <span class="count-badge">{len(items)} card{"s" if len(items) != 1 else ""}</span>
              </div>
              {group_subtitle_html}
            </div>
            <div class="group-actions">
              {group_link_html}
            </div>
          </div>
          <div class="grid">
            {''.join(card_blocks)}
          </div>
        </section>
        """)

    empty_state = (
        '<div class="empty">No credit card benefit items found in the response.</div>'
        if not group_sections
        else ""
    )

    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cathay Pacific Co-Branded Credit Cards (Grouped by Bank Page)</title>
  <style>
    :root {{
      --bg: #f3f6f6;
      --surface: #ffffff;
      --primary: #006564;
      --primary-dark: #004948;
      --primary-soft: #e6f1f1;
      --gold: #8c6d46;
      --gold-soft: #f7f2eb;
      --text: #1a242b;
      --muted: #5a6972;
      --border: #dce3e6;
      --shadow: 0 6px 20px rgba(0, 40, 40, 0.06);
    }}
    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang TC", "Microsoft JhengHei", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, var(--primary-dark), var(--primary));
      color: #fff;
      padding: 2.25rem 1.5rem;
    }}
    .container {{
      max-width: 1240px;
      margin: 0 auto;
    }}
    header h1 {{
      margin: 0 0 0.35rem;
      font-size: 1.7rem;
      font-weight: 600;
    }}
    header p {{
      margin: 0;
      opacity: 0.85;
      font-size: 0.88rem;
      word-break: break-all;
    }}
    .stats-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.75rem 1.5rem;
      margin-top: 1rem;
      font-size: 0.9rem;
    }}
    .stat-chip {{
      background: rgba(255, 255, 255, 0.14);
      padding: 0.3rem 0.75rem;
      border-radius: 999px;
    }}
    main {{
      padding: 1.75rem 1.5rem 3.5rem;
    }}
    .quick-nav {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.5rem;
      margin-bottom: 2rem;
      padding: 1rem;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 12px;
      box-shadow: var(--shadow);
    }}
    .nav-pill {{
      display: inline-flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.35rem 0.75rem;
      border-radius: 999px;
      background: var(--primary-soft);
      color: var(--primary-dark);
      text-decoration: none;
      font-size: 0.8rem;
      font-weight: 500;
      transition: background 0.15s ease, color 0.15s ease;
    }}
    .nav-pill:hover {{
      background: var(--primary);
      color: #fff;
    }}
    .pill-count {{
      background: rgba(0, 0, 0, 0.1);
      padding: 0.05rem 0.4rem;
      border-radius: 999px;
      font-size: 0.72rem;
    }}
    .group-section {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 1.5rem;
      margin-bottom: 2rem;
      box-shadow: var(--shadow);
    }}
    .group-header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-start;
      gap: 1rem;
      padding-bottom: 1.1rem;
      margin-bottom: 1.25rem;
      border-bottom: 2px solid var(--primary-soft);
    }}
    .group-title-row {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.65rem;
      margin-bottom: 0.3rem;
    }}
    .group-header h2 {{
      margin: 0;
      font-size: 1.25rem;
      color: var(--primary-dark);
    }}
    .count-badge {{
      background: var(--primary-soft);
      color: var(--primary);
      font-size: 0.78rem;
      font-weight: 600;
      padding: 0.2rem 0.6rem;
      border-radius: 999px;
    }}
    .group-url {{
      font-size: 0.84rem;
      color: var(--primary);
      text-decoration: none;
      word-break: break-all;
    }}
    .group-url:hover {{ text-decoration: underline; }}
    .group-url.muted {{ color: var(--muted); }}
    .group-btn {{
      display: inline-block;
      padding: 0.55rem 1rem;
      background: var(--primary);
      color: #fff;
      text-decoration: none;
      border-radius: 8px;
      font-size: 0.86rem;
      font-weight: 500;
      white-space: nowrap;
      transition: background 0.15s ease;
    }}
    .group-btn:hover {{ background: var(--primary-dark); }}
    .group-btn.disabled {{
      background: #cbd4d8;
      color: #5a6972;
      pointer-events: none;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 1.25rem;
    }}
    .card {{
      background: #fafcfc;
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      display: flex;
      flex-direction: column;
      transition: transform 0.16s ease, box-shadow 0.16s ease;
    }}
    .card:hover {{
      transform: translateY(-2px);
      box-shadow: 0 8px 20px rgba(0, 40, 40, 0.09);
    }}
    .card-media {{
      background: linear-gradient(180deg, #edf3f3 0%, #e2ebeb 100%);
      height: 170px;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 1rem;
      border-bottom: 1px solid var(--border);
    }}
    .card-media img {{
      max-width: 100%;
      max-height: 100%;
      object-fit: contain;
      border-radius: 6px;
    }}
    .img-fallback {{
      width: 100%;
      height: 100%;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--muted);
      font-size: 0.85rem;
      border: 1px dashed #bcc7cc;
      border-radius: 6px;
    }}
    .card-body {{
      padding: 1.1rem;
      display: flex;
      flex-direction: column;
      flex: 1;
    }}
    .tags {{
      display: flex;
      flex-wrap: wrap;
      gap: 0.35rem;
      margin-bottom: 0.55rem;
    }}
    .tag {{
      background: #e8eef0;
      color: #3d4d56;
      font-size: 0.7rem;
      font-weight: 600;
      padding: 0.15rem 0.5rem;
      border-radius: 4px;
    }}
    .tag-anchor {{
      background: var(--primary-soft);
      color: var(--primary-dark);
    }}
    .tag-rec {{
      background: var(--gold-soft);
      color: var(--gold);
      border: 1px solid rgba(140, 109, 70, 0.3);
    }}
    .card-title {{
      margin: 0 0 0.8rem;
      font-size: 1.05rem;
      font-weight: 600;
      color: var(--text);
    }}
    .earn-grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 0.5rem;
      margin-bottom: 0.85rem;
    }}
    .earn-box {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 0.5rem 0.6rem;
    }}
    .earn-rate {{
      font-size: 0.82rem;
      font-weight: 700;
      color: var(--primary);
    }}
    .earn-desc {{
      font-size: 0.74rem;
      color: var(--muted);
    }}
    .meta {{
      margin-top: auto;
      display: flex;
      flex-direction: column;
      gap: 0.5rem;
      font-size: 0.8rem;
      padding-top: 0.75rem;
      border-top: 1px solid var(--border);
    }}
    .meta-row {{
      display: flex;
      flex-direction: column;
    }}
    .label {{
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      font-size: 0.68rem;
      letter-spacing: 0.04em;
    }}
    .value {{
      color: var(--text);
    }}
    .url {{
      color: var(--primary);
      text-decoration: none;
      word-break: break-all;
    }}
    .url:hover {{ text-decoration: underline; }}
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
      <h1>Cathay Pacific Co-Branded Credit Cards</h1>
      <p>Source: {html.escape(source_url)}</p>
      <div class="stats-bar">
        <span class="stat-chip">Bank / Partner Pages: <strong>{total_groups}</strong></span>
        <span class="stat-chip">Total Cards: <strong>{total_cards}</strong></span>
      </div>
    </div>
  </header>
  <main class="container">
    {f'<nav class="quick-nav">{"".join(nav_pills)}</nav>' if nav_pills else ''}
    {empty_state}
    {''.join(group_sections)}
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

    grouped_cards: dict[str, list[dict]] = defaultdict(list)

    for item in benefits:
        if not isinstance(item, dict):
            continue

        abs_link = to_absolute_url(URL, item.get("cardLink"))
        group_key = get_group_url(abs_link)
        card_title = str(item.get("cardTitle") or "").strip()
        card_alt = str(item.get("cardImageAlt") or "").strip()

        grouped_cards[group_key].append({
            "cardTitle": card_title or card_alt,
            "cardImage": to_absolute_url(URL, item.get("cardImage")),
            "cardImageAlt": card_alt,
            "cardLink": abs_link,
            "cardIssuer": str(item.get("cardIssuer") or "").strip(),
            "cardAssociation": str(item.get("cardAssociation") or "").strip(),
            "cardType": str(item.get("cardType") or "").strip(),
            "country": str(item.get("country") or "").strip(),
            "baseLabel": str(item.get("baseLabel") or "").strip(),
            "baseDescription": str(item.get("baseDescription") or "").strip(),
            "acceleratedLabel": str(item.get("acceleratedLabel") or "").strip(),
            "acceleratedDescription": str(item.get("acceleratedDescription") or "").strip(),
            "defaultRecommend": bool(item.get("defaultRecommend", False)),
        })

    html_content = build_html(dict(grouped_cards), URL)
    OUTPUT_HTML.write_text(html_content, encoding="utf-8")
    print(
        f"Generated {OUTPUT_HTML.resolve()} "
        f"({sum(len(v) for v in grouped_cards.values())} cards across {len(grouped_cards)} bank pages)"
    )


if __name__ == "__main__":
    main()