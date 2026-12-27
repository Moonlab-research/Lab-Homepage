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
SERPAPI_URL = "https://serpapi.com/search.json"
OUTPUT = Path(__file__).resolve().parents[1] / "json_data" / "research.json"
SCHOLAR_ID = "Scholar citation ID"
SCHOLAR_SOURCE = "Google Scholar"


def citation_link(citation_id):
    if not re.fullmatch(rf"{PROFILE_ID}:[A-Za-z0-9_-]+", citation_id):
        raise ValueError("A publication is missing its Scholar citation ID.")
    query = urlencode({
        "user": PROFILE_ID, "hl": "en", "view_op": "view_citation",
        "citation_for_view": citation_id,
    })
    return f"{SCHOLAR_URL}?{query}"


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
        if not title:
            raise ValueError("A publication is missing its title.")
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
        publications.append({
            "Title": title,
            "Authors": authors,
            "Venue": venue,
            "Publication date": year.get_text(strip=True) if year else "",
            "Link": citation_link(citation_id),
            SCHOLAR_ID: citation_id,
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


def fetch_serpapi(api_key, **parameters):
    query = urlencode({
        "engine": "google_scholar_author", "author_id": PROFILE_ID, "hl": "en",
        "api_key": api_key, **parameters,
    })
    with urlopen(f"{SERPAPI_URL}?{query}", timeout=30) as response:
        result = json.load(response)
    if not isinstance(result, dict) or result.get("error"):
        raise ValueError("SerpApi did not return a successful Scholar response.")
    return result


def fetch_publications(api_key):
    if not api_key:
        query = urlencode({
            "user": PROFILE_ID, "hl": "en", "sortby": "pubdate", "pagesize": 100,
        })
        with urlopen(f"{SCHOLAR_URL}?{query}", timeout=30) as response:
            return parse_publications(response.read(), response.headers.get_content_charset())

    publications = {}
    start = 0
    while True:
        result = fetch_serpapi(api_key, sort="pubdate", num=100, start=start)
        articles = result.get("articles")
        if not isinstance(articles, list) or not articles:
            raise ValueError("SerpApi did not return the Scholar publication list.")
        for article in articles:
            title = article.get("title", "").strip()
            if not title:
                raise ValueError("A publication is missing its title.")
            citation_id = article.get("citation_id", "")
            link = citation_link(citation_id)
            year = str(article.get("year") or "")
            venue = article.get("publication") or ""
            publications.setdefault(link, {
                "Title": title,
                "Authors": article.get("authors") or "",
                "Venue": venue.removesuffix(f", {year}") if year else venue,
                "Publication date": year,
                "Link": link,
                SCHOLAR_ID: citation_id,
            })

        next_page = result.get("serpapi_pagination", {}).get("next")
        if not next_page:
            return list(publications.values())
        offsets = parse_qs(urlsplit(next_page).query)
        next_start = offsets.get("start", offsets.get("cstart", [""]))[0]
        if not next_start.isdecimal() or int(next_start) <= start:
            raise ValueError("SerpApi returned an invalid Scholar pagination offset.")
        start = int(next_start)


def fetch_description(citation_id, api_key):
    if not api_key:
        with urlopen(citation_link(citation_id), timeout=15) as response:
            return parse_description(response.read(), response.headers.get_content_charset())

    result = fetch_serpapi(api_key, view_op="view_citation", citation_id=citation_id)
    citation = result.get("citation")
    if not isinstance(citation, dict) or not citation.get("title"):
        raise ValueError("The Scholar citation API did not return a citation.")
    description = citation.get("description")
    return description.strip() if isinstance(description, str) else ""


def title_key(title):
    return "".join(character for character in normalize("NFKC", title).lower() if character.isalnum())


def merge_publications(scholar, previous):
    current_ids = {paper[SCHOLAR_ID] for paper in scholar}
    by_citation_id = {paper[SCHOLAR_ID]: index for index, paper in enumerate(previous) if paper.get(SCHOLAR_ID)}
    by_title = {
        title_key(paper["Title"]): index for index, paper in enumerate(previous)
        if paper.get(SCHOLAR_ID) not in current_ids
    }
    used = set()
    publications = []
    for paper in scholar:
        citation_id = paper[SCHOLAR_ID]
        index = by_citation_id.get(citation_id)
        if index is None:
            index = by_title.get(title_key(paper["Title"]))
        if index is None or index in used:
            publications.append({**paper, "Source": SCHOLAR_SOURCE})
            continue

        used.add(index)
        existing = previous[index]
        if existing.get("Source") == SCHOLAR_SOURCE:
            publications.append({**existing, **paper})
        else:
            merged = {**paper, **existing, SCHOLAR_ID: citation_id}
            if not merged.get("Description") and paper.get("Description"):
                merged["Description"] = paper["Description"]
            publications.append(merged)

    publications.extend(
        paper for index, paper in enumerate(previous)
        if index not in used and paper.get("Source") != SCHOLAR_SOURCE
    )
    return publications


def add_descriptions(publications, current_ids, api_key):
    missing = [
        paper for paper in publications
        if not paper.get("Description") and paper.get(SCHOLAR_ID) in current_ids
    ]
    added = 0
    for index, paper in enumerate(missing):
        if index:
            sleep(1)
        try:
            description = fetch_description(paper[SCHOLAR_ID], api_key)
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
    api_key = os.environ.get("SERPAPI_API_KEY", "").strip()
    source = "SerpApi" if api_key else "Google Scholar"
    try:
        scholar = fetch_publications(api_key)
    except HTTPError as error:
        raise SystemExit(f"Could not fetch the publication list from {source}: HTTP {error.code}.") from None
    except (URLError, TimeoutError):
        raise SystemExit(f"Could not connect to {source} to fetch the publication list.") from None
    except ValueError as error:
        raise SystemExit(f"Could not read the publication list from {source}: {error}") from None

    old_snapshot = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else "[]"
    previous = json.loads(old_snapshot)
    publications = merge_publications(scholar, previous)
    added = add_descriptions(publications, {paper[SCHOLAR_ID] for paper in scholar}, api_key)
    snapshot = json.dumps(publications, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    if old_snapshot != snapshot:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as temp:
            temp.write(snapshot)
        Path(temp.name).replace(OUTPUT)
    print(f"Read {len(scholar)} Scholar publications via {source} and added {added} descriptions.")


if __name__ == "__main__":
    main()
