"""Save the public Google Scholar profile's publication list for GitHub Pages."""

import json
import os
import re
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from unicodedata import normalize
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

from bs4 import BeautifulSoup


PROFILE_ID = "0Yw0wbYAAAAJ"
SCHOLAR_URL = "https://scholar.google.com/citations"
OUTPUT = Path(__file__).resolve().parents[1] / "json_data" / "research-scholar.json"
CURATED = OUTPUT.with_name("research.json")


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


def parse_description(html, encoding):
    page = BeautifulSoup(html, "html.parser", from_encoding=encoding)
    if not page.select_one("#gsc_oci_title"):
        raise ValueError("Scholar did not return a citation detail page.")
    for field in page.select(".gsc_oci_field"):
        if field.get_text(strip=True) == "Description":
            value = field.find_next_sibling(class_="gsc_oci_value")
            return value.get_text(" ", strip=True) if value else ""
    return ""


def fetch_description(link, api_key):
    if not api_key:
        with urlopen(link, timeout=15) as response:
            return parse_description(response.read(), response.headers.get_content_charset())

    citation_id = parse_qs(urlsplit(link).query)["citation_for_view"][0]
    query = urlencode({
        "engine": "google_scholar_author", "author_id": PROFILE_ID, "hl": "en",
        "view_op": "view_citation", "citation_id": citation_id, "api_key": api_key,
    })
    with urlopen(f"https://serpapi.com/search.json?{query}", timeout=15) as response:
        result = json.load(response)
    citation = result.get("citation")
    if not isinstance(citation, dict) or not citation.get("title"):
        raise ValueError("The Scholar citation API did not return a citation.")
    description = citation.get("description")
    return description.strip() if isinstance(description, str) else ""


def title_key(title):
    return "".join(character for character in normalize("NFKC", title).lower() if character.isalnum())


def add_descriptions(publications, previous, curated, api_key):
    curated_titles = {title_key(paper["Title"]) for paper in curated if paper.get("Description")}
    saved = {paper["Link"]: paper["Description"] for paper in previous if paper.get("Description")}
    for paper in publications:
        if paper["Link"] in saved:
            paper["Description"] = saved[paper["Link"]]

    missing = [
        paper for paper in publications
        if not paper.get("Description") and title_key(paper["Title"]) not in curated_titles
    ]
    added = 0
    for index, paper in enumerate(missing):
        if index:
            sleep(1)
        try:
            description = fetch_description(paper["Link"], api_key)
        except (URLError, TimeoutError, ValueError) as error:
            if isinstance(error, HTTPError) and error.code in (404, 410):
                continue
            source = "the Scholar citation API" if api_key else "Google Scholar"
            print(
                f"Could not read details from {source}. Keeping the publication list and saved descriptions.",
                file=sys.stderr,
            )
            break
        if description:
            paper["Description"] = description
            added += 1
    return added


def main():
    profile_query = urlencode({
        "user": PROFILE_ID, "hl": "en", "sortby": "pubdate", "pagesize": 100,
    })
    try:
        with urlopen(f"{SCHOLAR_URL}?{profile_query}", timeout=30) as response:
            publications = parse_publications(response.read(), response.headers.get_content_charset())
    except (URLError, ValueError) as error:
        raise SystemExit(f"Google Scholar sync failed: {error}") from error

    old_snapshot = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else "[]"
    previous = json.loads(old_snapshot)
    curated = json.loads(CURATED.read_text(encoding="utf-8"))
    added = add_descriptions(publications, previous, curated, os.environ.get("SERPAPI_API_KEY"))
    snapshot = json.dumps(publications, ensure_ascii=False, indent=2) + "\n"
    if old_snapshot != snapshot:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as temp:
            temp.write(snapshot)
        Path(temp.name).replace(OUTPUT)
    print(f"Read {len(publications)} publications from Google Scholar and added {added} descriptions.")


if __name__ == "__main__":
    main()
