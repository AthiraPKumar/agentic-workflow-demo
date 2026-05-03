from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)
REQUEST_TIMEOUT = 30
DEFAULT_LIMIT = 200
DEFAULT_KEYWORD = "product manager"
DEFAULT_LANGUAGE = "english"
JOB_COLUMNS = [
    "title",
    "company",
    "location",
    "remote_scope",
    "language",
    "keyword_match",
    "salary",
    "job_type",
    "seniority",
    "posted_date",
    "tags",
    "summary",
    "job_url",
    "apply_url",
    "source_site",
    "scraped_at",
]


def normalize_space(value: str) -> str:
    return re.sub(r"\s+", " ", unescape(value or "")).strip()


def write_debug_log(name: str, content: str) -> None:
    tmp_dir = Path(".tmp")
    tmp_dir.mkdir(exist_ok=True)
    (tmp_dir / name).write_text(content, encoding="utf-8")


class LinkCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "a":
            return
        attr_map = dict(attrs)
        href = attr_map.get("href")
        if href:
            self.links.append(href)


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = normalize_space(data)
        if text:
            self.parts.append(text)

    def text(self) -> str:
        return "\n".join(self.parts)


def fetch_text(url: str) -> str:
    split = urllib.parse.urlsplit(url)
    safe_url = urllib.parse.urlunsplit(
        (
            split.scheme,
            split.netloc.encode("idna").decode("ascii"),
            urllib.parse.quote(split.path, safe="/%"),
            split.query,
            split.fragment,
        )
    )
    request = urllib.request.Request(
        safe_url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        },
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def post_form(url: str, form_data: list[tuple[str, str]]) -> str:
    encoded = urllib.parse.urlencode(form_data).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=encoded,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json,text/plain,*/*",
        },
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def absolute_url(base_url: str, maybe_relative: str) -> str:
    return urllib.parse.urljoin(base_url, maybe_relative)


def canonical_job_url(url: str) -> str:
    split = urllib.parse.urlsplit(url)
    path = re.sub(r"/+", "/", split.path).rstrip("/") + "/"
    return urllib.parse.urlunsplit((split.scheme, split.netloc, path, "", ""))


def is_ascii_safe_url(url: str) -> bool:
    try:
        url.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def looks_like_job_url(url: str, base_netloc: str) -> bool:
    split = urllib.parse.urlsplit(url)
    if split.netloc and split.netloc != base_netloc:
        return False
    return "/job/" in split.path


def extract_sitemap_urls(base_url: str) -> list[str]:
    candidates = [
        urllib.parse.urljoin(base_url, "/robots.txt"),
        urllib.parse.urljoin(base_url, "/wp-sitemap-posts-job-1.xml"),
        urllib.parse.urljoin(base_url, "/job-sitemap.xml"),
        urllib.parse.urljoin(base_url, "/sitemap_index.xml"),
    ]
    discovered: list[str] = []
    seen = set()
    for candidate in candidates:
        try:
            content = fetch_text(candidate)
        except Exception as exc:  # pragma: no cover - network behavior
            write_debug_log("scrape_sitemap_error.txt", f"{candidate}\n{exc}\n")
            continue
        if candidate.endswith("robots.txt"):
            for line in content.splitlines():
                if line.lower().startswith("sitemap:"):
                    sitemap_url = line.split(":", 1)[1].strip()
                    if sitemap_url and sitemap_url not in seen:
                        discovered.append(sitemap_url)
                        seen.add(sitemap_url)
            continue
        if candidate not in seen:
            discovered.append(candidate)
            seen.add(candidate)
    return discovered


def parse_xml_locs(xml_text: str) -> list[str]:
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []
    locs: list[str] = []
    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag == "loc" and elem.text:
            locs.append(normalize_space(elem.text))
    return locs


def collect_job_urls_from_sitemaps(base_url: str) -> list[str]:
    base_netloc = urllib.parse.urlsplit(base_url).netloc
    job_urls: list[str] = []
    queue = extract_sitemap_urls(base_url)
    visited = set()
    while queue:
        sitemap_url = queue.pop(0)
        if sitemap_url in visited:
            continue
        visited.add(sitemap_url)
        try:
            xml_text = fetch_text(sitemap_url)
        except Exception as exc:  # pragma: no cover - network behavior
            write_debug_log("scrape_sitemap_error.txt", f"{sitemap_url}\n{exc}\n")
            continue
        for loc in parse_xml_locs(xml_text):
            if loc.endswith(".xml"):
                if loc not in visited:
                    queue.append(loc)
            elif looks_like_job_url(loc, base_netloc):
                job_urls.append(canonical_job_url(loc))
    return job_urls


def collect_job_urls_from_listing_page(base_url: str) -> list[str]:
    base_netloc = urllib.parse.urlsplit(base_url).netloc
    urls: list[str] = []
    seen = set()
    for page_number in range(1, 11):
        page_url = base_url if page_number == 1 else absolute_url(base_url, f"/page/{page_number}/")
        try:
            html = fetch_text(page_url)
        except Exception as exc:  # pragma: no cover - network behavior
            write_debug_log("scrape_listing_error.txt", f"{page_url}\n{exc}\n")
            continue
        parser = LinkCollector()
        parser.feed(html)
        page_added = 0
        for href in parser.links:
            url = canonical_job_url(absolute_url(base_url, href))
            if looks_like_job_url(url, base_netloc) and url not in seen:
                urls.append(url)
                seen.add(url)
                page_added += 1
        if page_added == 0 and page_number > 1:
            break
    return urls


def extract_title(html_text: str) -> str:
    match = re.search(r"<h1[^>]*>(.*?)</h1>", html_text, flags=re.IGNORECASE | re.DOTALL)
    return normalize_space(re.sub(r"<[^>]+>", " ", match.group(1))) if match else ""


def extract_apply_url(html_text: str, job_url: str) -> str:
    matches = re.findall(
        r'<a[^>]+href="([^"]+)"[^>]*>\s*Apply for job\s*</a>',
        html_text,
        flags=re.IGNORECASE,
    )
    return absolute_url(job_url, matches[0]) if matches else ""


def extract_tagged_as(text: str) -> list[str]:
    match = re.search(r"Tagged as:\s*(.+)", text, flags=re.IGNORECASE)
    if not match:
        return []
    return [normalize_space(part) for part in match.group(1).split(",") if normalize_space(part)]


def sentence_summary(text: str, title: str, company: str, limit: int = 320) -> str:
    clean = normalize_space(text)
    if not clean:
        return ""
    if title and clean.startswith(title):
        clean = clean[len(title) :].strip(" :-")
    if company and clean.startswith(company):
        clean = clean[len(company) :].strip(" :-")
    if len(clean) <= limit:
        return clean
    truncated = clean[:limit].rsplit(" ", 1)[0].strip()
    return truncated + "..."


@dataclass
class JobRecord:
    title: str
    company: str
    location: str
    remote_scope: str
    language: str
    keyword_match: str
    salary: str
    job_type: str
    seniority: str
    posted_date: str
    tags: str
    summary: str
    job_url: str
    apply_url: str
    source_site: str
    scraped_at: str

    def as_dict(self) -> dict[str, str]:
        return {column: getattr(self, column) for column in JOB_COLUMNS}


def extract_nonce(base_url: str) -> str:
    html = fetch_text(base_url)
    match = re.search(r"nonce:\s*'([^']+)'", html)
    if not match:
        raise ValueError("Could not find ERJ nonce in homepage HTML")
    return match.group(1)


def strip_tags(fragment: str) -> str:
    return normalize_space(re.sub(r"<[^>]+>", " ", fragment))


def parse_card_blocks(html_fragment: str) -> list[dict[str, str]]:
    blocks = re.findall(
        r'<a href="(https://euremotejobs\.com/job/[^"]+)" class="job-card-link">\s*<div class="job-card.*?</a>',
        html_fragment,
        flags=re.IGNORECASE | re.DOTALL,
    )
    cards: list[dict[str, str]] = []
    for job_url in blocks:
        full_block_match = re.search(
            rf'(<a href="{re.escape(job_url)}" class="job-card-link">.*?</a>)',
            html_fragment,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if not full_block_match:
            continue
        block = full_block_match.group(1)
        title = strip_tags(re.search(r'<h2 class="job-title">(.*?)</h2>', block, re.DOTALL).group(1)) if re.search(r'<h2 class="job-title">(.*?)</h2>', block, re.DOTALL) else ""
        company = strip_tags(re.search(r'<div class="company-name">(.*?)</div>', block, re.DOTALL).group(1)) if re.search(r'<div class="company-name">(.*?)</div>', block, re.DOTALL) else ""
        location = strip_tags(re.search(r'<div class="meta-item meta-location">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL).group(1)) if re.search(r'<div class="meta-item meta-location">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL) else ""
        job_type = strip_tags(re.search(r'<div class="meta-item meta-type">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL).group(1)) if re.search(r'<div class="meta-item meta-type">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL) else ""
        seniority = strip_tags(re.search(r'<div class="meta-item meta-level">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL).group(1)) if re.search(r'<div class="meta-item meta-level">.*?<img[^>]*>(.*?)</div>', block, re.DOTALL) else ""
        posted_date = strip_tags(re.search(r'<div class="job-time">(.*?)</div>', block, re.DOTALL).group(1)) if re.search(r'<div class="job-time">(.*?)</div>', block, re.DOTALL) else ""
        cards.append(
            {
                "job_url": canonical_job_url(job_url),
                "title": title,
                "company": company,
                "location": location,
                "remote_scope": location,
                "job_type": job_type,
                "seniority": seniority,
                "posted_date": posted_date,
            }
        )
    return cards


def fetch_filtered_job_cards(base_url: str, keyword: str, language_filter: str, limit: int) -> list[dict[str, str]]:
    nonce = extract_nonce(base_url)
    ajax_url = urllib.parse.urljoin(base_url, "/wp-admin/admin-ajax.php")
    page = 1
    cards: list[dict[str, str]] = []
    seen_urls = set()
    while len(cards) < limit:
        body = [
            ("action", "erj_ajax_search"),
            ("nonce", nonce),
            ("page", str(page)),
            ("website", ""),
            ("search_keywords", keyword),
            ("search_language[]", language_filter),
        ]
        raw = post_form(ajax_url, body)
        data = json.loads(raw)
        payload = data.get("data", {})
        html_fragment = payload.get("html", "")
        page_cards = parse_card_blocks(html_fragment)
        if not page_cards:
            break
        for card in page_cards:
            if card["job_url"] in seen_urls:
                continue
            cards.append(card)
            seen_urls.add(card["job_url"])
            if len(cards) >= limit:
                break
        if not payload.get("has_more"):
            break
        page += 1
    return cards


def parse_job_detail(job_url: str, source_site: str, keyword: str, language_filter: str, seed: dict[str, str]) -> JobRecord | None:
    html_text = fetch_text(job_url)
    title = seed.get("title") or extract_title(html_text)
    if "product manager" not in title.lower():
        return None

    company_match = re.search(r'<li class="job-company">\s*<a [^>]+>(.*?)</a>', html_text, flags=re.DOTALL)
    company = strip_tags(company_match.group(1)) if company_match else seed.get("company", "")
    location_match = re.search(r'<li class="location">\s*<a [^>]+>(.*?)</a>', html_text, flags=re.DOTALL)
    location = strip_tags(location_match.group(1)) if location_match else seed.get("location", "")
    posted_match = re.search(r'<li class="date-posted">(.*?)</li>', html_text, flags=re.DOTALL)
    posted_date = strip_tags(posted_match.group(1)) if posted_match else seed.get("posted_date", "")
    type_match = re.search(r'<li class="job-type[^"]*">(.*?)</li>', html_text, flags=re.DOTALL)
    job_type = strip_tags(type_match.group(1)) if type_match else seed.get("job_type", "")
    salary_match = re.search(r"Salary:\s*([^<\n]+)", html_text, flags=re.IGNORECASE)
    salary = normalize_space(salary_match.group(1)) if salary_match else ""
    tags_match = re.search(r'<p class="job_tags">Tagged as:\s*(.*?)</p>', html_text, flags=re.IGNORECASE | re.DOTALL)
    tags_list = [strip_tags(part) for part in (tags_match.group(1).split(",") if tags_match else []) if strip_tags(part)]
    seniority = seed.get("seniority", "")
    if not seniority:
        seniority = next((tag.title() for tag in tags_list if tag.lower() in {"entry level", "junior", "mid-level", "senior", "staff", "principal"}), "")

    summary = ""
    overview_match = re.search(
        r'<div class="job_listing-description.*?<h2[^>]*>Overview</h2>(.*?)<div class="job-meta',
        html_text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if overview_match:
        paragraphs = re.findall(r"<p>(.*?)</p>", overview_match.group(1), flags=re.DOTALL | re.IGNORECASE)
        cleaned = [strip_tags(p) for p in paragraphs if strip_tags(p)]
        summary = sentence_summary(" ".join(cleaned[:2]), title=title, company=company)

    language = "English"
    remote_scope = location or seed.get("remote_scope", "")
    apply_url = extract_apply_url(html_text, job_url)
    keyword_match = keyword
    scraped_at = datetime.now(timezone.utc).isoformat()

    return JobRecord(
        title=title,
        company=company,
        location=location,
        remote_scope=remote_scope,
        language=language,
        keyword_match=keyword_match,
        salary=salary,
        job_type=job_type,
        seniority=seniority,
        posted_date=posted_date,
        tags=", ".join(tags_list),
        summary=summary,
        job_url=canonical_job_url(job_url),
        apply_url=apply_url,
        source_site=source_site,
        scraped_at=scraped_at,
    )


def prioritize_candidate_urls(candidate_urls: list[str], keyword: str) -> list[str]:
    keyword_tokens = [token for token in re.split(r"\W+", keyword.lower()) if token]
    scored: list[tuple[int, str]] = []
    for url in candidate_urls:
        slug = urllib.parse.urlsplit(url).path.lower()
        score = 0
        for token in keyword_tokens:
            if token in slug:
                score += 3
        if "product" in slug:
            score += 2
        if "manager" in slug:
            score += 2
        if "head-of-product" in slug or "principal-product-manager" in slug:
            score += 2
        scored.append((score, url))
    scored.sort(key=lambda item: (-item[0], item[1]))
    return [url for _, url in scored]


def collect_jobs(base_url: str, keyword: str, language_filter: str, limit: int) -> list[dict[str, str]]:
    jobs: list[dict[str, str]] = []
    seen_job_urls = set()
    candidate_cards = fetch_filtered_job_cards(base_url, keyword, language_filter, limit)
    for card in candidate_cards:
        if len(jobs) >= limit:
            break
        url = card["job_url"]
        try:
            record = parse_job_detail(
                url,
                source_site=base_url,
                keyword=keyword,
                language_filter=language_filter,
                seed=card,
            )
        except Exception as exc:  # pragma: no cover - network behavior
            write_debug_log("scrape_job_error.txt", f"{url}\n{exc}\n")
            continue
        if not record:
            continue
        if record.job_url in seen_job_urls:
            continue
        jobs.append(record.as_dict())
        seen_job_urls.add(record.job_url)
        time.sleep(0.2)
    return jobs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--keyword", default=DEFAULT_KEYWORD)
    parser.add_argument("--language", default=DEFAULT_LANGUAGE)
    parser.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    parser.add_argument("--output-json", required=True)
    args = parser.parse_args()

    try:
        jobs = collect_jobs(
            base_url=args.base_url,
            keyword=args.keyword,
            language_filter=args.language,
            limit=args.limit,
        )
    except urllib.error.URLError as exc:
        write_debug_log("scrape_network_error.txt", str(exc))
        print(json.dumps({"valid": False, "error": str(exc)}))
        return 2
    except Exception as exc:  # pragma: no cover - defensive
        write_debug_log("scrape_unhandled_error.txt", str(exc))
        print(json.dumps({"valid": False, "error": str(exc)}))
        return 2

    output_path = Path(args.output_json)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "source_site": args.base_url,
        "keyword": args.keyword,
        "language": args.language,
        "limit": args.limit,
        "count": len(jobs),
        "columns": JOB_COLUMNS,
        "jobs": jobs,
    }
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=True), encoding="utf-8")
    print(json.dumps({"valid": True, "path": str(output_path), "count": len(jobs)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
