"""Save the public Google Scholar profile's publication list for GitHub Pages."""

import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

from bs4 import BeautifulSoup


PROFILE_ID = "0Yw0wbYAAAAJ"
SCHOLAR_URL = "https://scholar.google.com/citations"
OUTPUT = Path(__file__).resolve().parents[1] / "json_data" / "research-scholar.json"


def parse_publications(html, encoding):
    page = BeautifulSoup(html, "html.parser", from_encoding=encoding)
    rows = page.select("#gsc_a_b tr.gsc_a_tr")
    more = page.select_one("#gsc_bpf_more")
    if not rows or not more or not more.has_attr("disabled"):
        raise ValueError("Google Scholar did not return the complete publication list.")

    publications = []
    seen_ids = set()
    for row in rows:
        title_link = row.select_one(".gsc_a_at[href]")
        if title_link is None:
            raise ValueError("A publication is missing its Scholar link.")
        title = title_link.get_text(" ", strip=True)
        params = parse_qs(urlsplit(title_link["href"]).query)
        citation_id = params.get("citation_for_view", [""])[0]
        if not title or not re.fullmatch(rf"{PROFILE_ID}:[A-Za-z0-9_-]+", citation_id):
            raise ValueError("A publication is missing its title or Scholar citation ID.")
        if citation_id in seen_ids:
            continue
        seen_ids.add(citation_id)

        details = row.select(".gsc_a_t > .gs_gray")
        authors = details[0].get_text(" ", strip=True) if details else ""
        venue = ""
        if len(details) > 1:
            inline_year = details[1].select_one(".gs_oph")
            if inline_year:
                inline_year.decompose()
            venue = details[1].get_text(" ", strip=True)
        year = row.select_one(".gsc_a_y")
        citation_query = urlencode({
            "user": PROFILE_ID, "hl": "en", "view_op": "view_citation",
            "citation_for_view": citation_id,
        })
        publications.append({
            "Title": title,
            "Authors": authors,
            "Venue": venue,
            "Publication date": year.get_text(strip=True) if year else "",
            "Link": f"{SCHOLAR_URL}?{citation_query}",
        })
    return publications


def main():
    profile_query = urlencode({
        "user": PROFILE_ID, "hl": "en", "sortby": "pubdate", "pagesize": 100,
    })
    try:
        with urlopen(f"{SCHOLAR_URL}?{profile_query}", timeout=30) as response:
            publications = parse_publications(response.read(), response.headers.get_content_charset())
    except (URLError, ValueError) as error:
        raise SystemExit(f"Google Scholar sync failed: {error}") from error

    snapshot = json.dumps(publications, ensure_ascii=False, indent=2) + "\n"
    if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != snapshot:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as temp:
            temp.write(snapshot)
        Path(temp.name).replace(OUTPUT)
    print(f"Read {len(publications)} publications from Google Scholar.")


if __name__ == "__main__":
    main()
