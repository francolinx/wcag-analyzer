"""
WCAG Analyzer - LangGraph 3-Agent Workflow

Agent 1: Crawler  - Fetches URL and extracts DOM elements
Agent 2: Analyzer - Sends each element to NVIDIA Nemotron for WCAG analysis
Agent 3: Reporter - Aggregates results into a structured report with scoring

State flows:  Crawler -> Analyzer -> Reporter -> END
"""

from typing import TypedDict, List, Optional, Dict, Any
from langgraph.graph import StateGraph, END
from crawler import crawl_url
from nemotron_client import analyze_with_nemotron

# ──────────────────────────────────────────────────────────────────────────────
# State schemas
# ──────────────────────────────────────────────────────────────────────────────

class Violation(TypedDict):
    criterion: str
    criterion_name: str
    severity: str       # "critical" | "warning" | "pass"
    issue: str
    current_code: str
    fix_code: str
    explanation: str


class ElementAnalysis(TypedDict):
    element_type: str
    html_snippet: str
    violations: List[Violation]
    compliant: bool


class WCAGReport(TypedDict):
    url: str
    overall_score: int
    total_elements: int
    critical_count: int
    warning_count: int
    pass_count: int
    violations_by_criterion: Dict[str, int]
    detailed_results: List[ElementAnalysis]
    summary_text: str


class WCAGState(TypedDict):
    url: str
    html_content: Optional[str]
    elements: List[Dict[str, Any]]
    analyzed_elements: List[ElementAnalysis]
    report: Optional[WCAGReport]
    error: Optional[str]
    progress: Optional[str]


# ──────────────────────────────────────────────────────────────────────────────
# Agent 1: Crawler Node
# ──────────────────────────────────────────────────────────────────────────────

MAX_ELEMENTS = 30  # Cap to keep analysis fast for the hackathon demo


def crawler_node(state: WCAGState) -> dict:
    """Fetch the target URL and extract accessibility-relevant DOM elements."""
    url = state["url"]

    try:
        html, elements = crawl_url(url)
        # Limit elements for speed during the 2-hour hackathon
        capped = elements[:MAX_ELEMENTS]
        return {
            "html_content": html,
            "elements": capped,
            "progress": f"Crawled {url} — found {len(elements)} elements (analyzing top {len(capped)})",
        }
    except Exception as e:
        return {
            "html_content": None,
            "elements": [],
            "error": f"Crawl failed: {e}",
            "progress": f"Error crawling {url}: {e}",
        }


# ──────────────────────────────────────────────────────────────────────────────
# Agent 2: Analyzer Node (calls NVIDIA Nemotron for each element)
# ──────────────────────────────────────────────────────────────────────────────

def analyzer_node(state: WCAGState) -> dict:
    """Analyze each extracted element with NVIDIA Nemotron for WCAG compliance."""
    elements = state.get("elements", [])

    if not elements:
        return {
            "analyzed_elements": [],
            "progress": "No elements to analyze.",
        }

    analyzed: List[ElementAnalysis] = []

    for i, elem in enumerate(elements):
        result = analyze_with_nemotron(
            element_html=elem.get("html", ""),
            element_type=elem.get("type", "other"),
            tag=elem.get("tag", ""),
            attributes=elem.get("attributes", {}),
            context=elem.get("context", ""),
        )

        analyzed.append(
            ElementAnalysis(
                element_type=elem.get("type", "other"),
                html_snippet=elem.get("html", ""),
                violations=result.get("violations", []),
                compliant=result.get("compliant", True),
            )
        )

    return {
        "analyzed_elements": analyzed,
        "progress": f"Analyzed {len(analyzed)} elements with Nemotron.",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Agent 3: Reporter Node
# ──────────────────────────────────────────────────────────────────────────────

# Human-readable names for WCAG criteria
WCAG_CRITERIA_NAMES: Dict[str, str] = {
    "1.1.1": "Non-text Content",
    "1.3.1": "Info and Relationships",
    "1.4.3": "Contrast Minimum",
    "2.1.1": "Keyboard",
    "2.4.4": "Link Purpose",
    "2.4.6": "Headings and Labels",
    "3.3.1": "Error Identification",
    "3.3.2": "Labels or Instructions",
}


def reporter_node(state: WCAGState) -> dict:
    """Aggregate analysis results into a structured accessibility report."""
    analyzed = state.get("analyzed_elements", [])
    url = state.get("url", "")

    total = len(analyzed)

    # Count violations by severity
    critical = 0
    warning = 0
    all_violations: List[Violation] = []

    for elem in analyzed:
        for v in elem.get("violations", []):
            sev = v.get("severity", "").lower()
            if sev == "critical":
                critical += 1
            elif sev == "warning":
                warning += 1
            all_violations.append(v)

    # Elements with no violations count as passing
    elements_with_issues = sum(
        1 for e in analyzed if e.get("violations") and len(e["violations"]) > 0
    )
    passed = total - elements_with_issues

    # Calculate score: start at 100, deduct points per violation
    if total == 0:
        score = 100
    else:
        # Deduct 10 per critical, 5 per warning, floor at 0
        raw_score = 100 - (critical * 10) - (warning * 5)
        score = max(0, min(100, raw_score))

    # Group violations by criterion
    by_criterion: Dict[str, int] = {}
    for v in all_violations:
        crit = v.get("criterion", "unknown")
        by_criterion[crit] = by_criterion.get(crit, 0) + 1

    # Build human-readable summary
    summary_parts = [
        f"Accessibility analysis of {url}",
        f"Score: {score}/100",
        f"Elements analyzed: {total}",
        f"Critical issues: {critical}",
        f"Warnings: {warning}",
        f"Passing elements: {passed}",
    ]
    if by_criterion:
        summary_parts.append("\nViolations by WCAG criterion:")
        for crit, count in sorted(by_criterion.items()):
            name = WCAG_CRITERIA_NAMES.get(crit, crit)
            summary_parts.append(f"  {crit} {name}: {count}")

    report = WCAGReport(
        url=url,
        overall_score=score,
        total_elements=total,
        critical_count=critical,
        warning_count=warning,
        pass_count=passed,
        violations_by_criterion=by_criterion,
        detailed_results=analyzed,
        summary_text="\n".join(summary_parts),
    )

    return {
        "report": report,
        "progress": "Report generated.",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Build the LangGraph workflow
# ──────────────────────────────────────────────────────────────────────────────

def build_wcag_graph():
    """Compile the 3-agent LangGraph: Crawler -> Analyzer -> Reporter."""
    builder = StateGraph(WCAGState)

    # Add agent nodes
    builder.add_node("crawler", crawler_node)
    builder.add_node("analyzer", analyzer_node)
    builder.add_node("reporter", reporter_node)

    # Wire the linear pipeline
    builder.set_entry_point("crawler")
    builder.add_edge("crawler", "analyzer")
    builder.add_edge("analyzer", "reporter")
    builder.add_edge("reporter", END)

    return builder.compile()
