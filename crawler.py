"""
WCAG Crawler Agent - Extracts DOM elements from a URL for accessibility analysis.
"""

import requests
from bs4 import BeautifulSoup, Tag
from typing import List, Dict, Tuple, Optional
import re


def crawl_url(url: str) -> Tuple[str, List[Dict]]:
    """
    Fetch a URL and extract accessibility-relevant DOM elements.
    
    Args:
        url: The URL to crawl
        
    Returns:
        Tuple of (raw HTML string, list of element dicts)
    """
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.5",
    }

    session = requests.Session()
    session.headers.update(headers)

    try:
        response = session.get(url, timeout=15, verify=True, allow_redirects=True)
        response.raise_for_status()
    except requests.exceptions.SSLError:
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        response = session.get(url, timeout=15, verify=False, allow_redirects=True)
    except requests.exceptions.HTTPError as e:
        # Some sites block; try with a different User-Agent
        alt_headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) "
                "Version/17.0 Safari/605.1.15"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        try:
            response = requests.get(url, headers=alt_headers, timeout=15, allow_redirects=True)
            response.raise_for_status()
        except requests.exceptions.RequestException:
            raise RuntimeError(f"Failed to fetch URL: {e}")
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"Failed to fetch URL: {e}")

    html = response.text
    soup = BeautifulSoup(html, "html.parser")

    elements: List[Dict] = []

    # --- Extract images ---
    for img in soup.find_all("img"):
        elements.append({
            "type": "image",
            "tag": "img",
            "html": _truncate_html(str(img)),
            "attributes": _get_attrs(img),
            "context": _get_context(img),
        })

    # --- Extract buttons ---
    for btn in soup.find_all("button"):
        elements.append({
            "type": "button",
            "tag": "button",
            "html": _truncate_html(str(btn)),
            "attributes": _get_attrs(btn),
            "context": _get_context(btn),
        })

    # Also grab input[type=button] and input[type=submit]
    for inp in soup.find_all("input", attrs={"type": re.compile(r"^(button|submit)$", re.I)}):
        elements.append({
            "type": "button",
            "tag": "input",
            "html": _truncate_html(str(inp)),
            "attributes": _get_attrs(inp),
            "context": _get_context(inp),
        })

    # --- Extract links ---
    for link in soup.find_all("a", href=True):
        elements.append({
            "type": "link",
            "tag": "a",
            "html": _truncate_html(str(link)),
            "attributes": _get_attrs(link),
            "context": _get_context(link),
        })

    # --- Extract form inputs (excluding buttons already captured) ---
    for inp in soup.find_all(["input", "textarea", "select"]):
        input_type = (inp.get("type") or "text").lower()
        if input_type in ("button", "submit", "hidden"):
            continue
        elements.append({
            "type": "input",
            "tag": inp.name,
            "html": _truncate_html(str(inp)),
            "attributes": _get_attrs(inp),
            "context": _get_context(inp),
        })

    # --- Extract headings ---
    for heading in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        elements.append({
            "type": "heading",
            "tag": heading.name,
            "html": _truncate_html(str(heading)),
            "attributes": _get_attrs(heading),
            "context": _get_context(heading),
        })

    # --- Extract forms (top-level) ---
    for form in soup.find_all("form"):
        elements.append({
            "type": "form",
            "tag": "form",
            "html": _truncate_html(str(form), max_len=500),
            "attributes": _get_attrs(form),
            "context": _get_context(form),
        })

    return html, elements


def _truncate_html(html: str, max_len: int = 300) -> str:
    """Truncate an HTML snippet to avoid sending massive payloads to the LLM."""
    if len(html) <= max_len:
        return html
    return html[:max_len] + "..."


def _get_attrs(tag: Tag) -> Dict:
    """Extract all attributes from a BeautifulSoup tag."""
    return dict(tag.attrs) if tag.attrs else {}


def _get_context(tag: Tag, max_len: int = 200) -> str:
    """Get surrounding text context for an element."""
    parent = tag.parent
    if parent is None:
        return ""
    text = parent.get_text(separator=" ", strip=True)
    return text[:max_len] if text else ""
