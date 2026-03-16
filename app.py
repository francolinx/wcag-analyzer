"""
WCAG 2.1 AA Accessibility Analyzer — Streamlit UI
Powered by NVIDIA Nemotron + LangGraph
"""

import streamlit as st
from wcag_analyzer import build_wcag_graph

# ──────────────────────────────────────────────────────────────────────────────
# Page config
# ──────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="WCAG 2.1 AA Accessibility Analyzer",
    page_icon="♿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ──────────────────────────────────────────────────────────────────────────────
# Custom CSS
# ──────────────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* Global */
    .block-container { max-width: 960px; padding-top: 2rem; }

    /* Header badge */
    .nvidia-badge {
        display: inline-block;
        background: #76b900;
        color: #000;
        font-weight: 700;
        font-size: 0.75rem;
        padding: 3px 10px;
        border-radius: 4px;
        margin-left: 10px;
        vertical-align: middle;
    }
    .langgraph-badge {
        display: inline-block;
        background: #1c1c1c;
        color: #fff;
        font-weight: 700;
        font-size: 0.75rem;
        padding: 3px 10px;
        border-radius: 4px;
        margin-left: 6px;
        vertical-align: middle;
    }

    /* Score gauge */
    .score-container {
        text-align: center;
        padding: 1.5rem 0;
    }
    .score-big {
        font-size: 3.5rem;
        font-weight: 800;
        line-height: 1;
    }
    .score-label {
        font-size: 0.9rem;
        color: #888;
        margin-top: 0.25rem;
    }

    /* Severity pills */
    .pill {
        display: inline-block;
        padding: 4px 14px;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.85rem;
        margin-right: 6px;
    }
    .pill-critical { background: #ff4b4b22; color: #ff4b4b; border: 1px solid #ff4b4b; }
    .pill-warning  { background: #ffa60022; color: #ffa600; border: 1px solid #ffa600; }
    .pill-pass     { background: #21c35422; color: #21c354; border: 1px solid #21c354; }

    /* Violation card */
    .violation-card {
        border: 1px solid #333;
        border-radius: 8px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        background: #0e1117;
    }
    .violation-card h4 { margin-top: 0; }

    /* Criterion tag */
    .criterion-tag {
        display: inline-block;
        background: #262730;
        padding: 2px 8px;
        border-radius: 4px;
        font-size: 0.8rem;
        color: #ccc;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────────────────────
# Header
# ──────────────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <h1 style="margin-bottom:0;">
        ♿ WCAG 2.1 AA Accessibility Analyzer
        <span class="nvidia-badge">NVIDIA Nemotron</span>
        <span class="langgraph-badge">LangGraph</span>
    </h1>
    """,
    unsafe_allow_html=True,
)
st.caption("3-agent AI system: Crawler → Analyzer → Reporter  |  NVIDIA GTC Hackathon — Agents for Impact")
st.divider()

# ──────────────────────────────────────────────────────────────────────────────
# URL Input
# ──────────────────────────────────────────────────────────────────────────────
col_input, col_btn = st.columns([5, 1])
with col_input:
    url = st.text_input(
        "Website URL",
        placeholder="https://www.w3.org/WAI/demos/bad/",
        label_visibility="collapsed",
    )
with col_btn:
    analyze_clicked = st.button("Analyze", type="primary", use_container_width=True)

# ──────────────────────────────────────────────────────────────────────────────
# Analysis pipeline
# ──────────────────────────────────────────────────────────────────────────────
if analyze_clicked:
    if not url or not url.startswith("http"):
        st.error("Please enter a valid URL starting with http:// or https://")
        st.stop()

    # Progress indicators
    progress_bar = st.progress(0, text="Initializing agents...")

    with st.spinner(""):
        # Build graph
        graph = build_wcag_graph()

        # Step 1: Crawl
        progress_bar.progress(10, text="Agent 1 — Crawling website...")

        initial_state = {
            "url": url,
            "html_content": None,
            "elements": [],
            "analyzed_elements": [],
            "report": None,
            "error": None,
            "progress": None,
        }

        try:
            result = graph.invoke(initial_state)
        except Exception as e:
            st.error(f"Analysis failed: {e}")
            st.stop()

    progress_bar.progress(100, text="Analysis complete.")

    # Check for errors
    if result.get("error"):
        st.error(f"Error: {result['error']}")
        st.stop()

    report = result.get("report")
    if not report:
        st.error("No report generated. Please check the URL and try again.")
        st.stop()

    # ──────────────────────────────────────────────────────────────────────
    # RESULTS
    # ──────────────────────────────────────────────────────────────────────

    st.divider()

    # --- Score + Severity summary ---
    score = report["overall_score"]
    if score >= 80:
        score_color = "#21c354"
    elif score >= 50:
        score_color = "#ffa600"
    else:
        score_color = "#ff4b4b"

    col_score, col_counts = st.columns([1, 2])

    with col_score:
        st.markdown(
            f"""
            <div class="score-container">
                <div class="score-big" style="color: {score_color};">{score}</div>
                <div class="score-label">Overall Score / 100</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_counts:
        st.markdown("### Summary")
        st.markdown(
            f"""
            <span class="pill pill-critical">Critical: {report['critical_count']}</span>
            <span class="pill pill-warning">Warning: {report['warning_count']}</span>
            <span class="pill pill-pass">Pass: {report['pass_count']}</span>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(f"**Elements analyzed:** {report['total_elements']}")
        st.markdown(f"**URL:** `{report['url']}`")

    st.divider()

    # --- Violations by WCAG Criterion ---
    by_criterion = report.get("violations_by_criterion", {})
    if by_criterion:
        st.markdown("### Violations by WCAG Criterion")
        WCAG_NAMES = {
            "1.1.1": "Non-text Content",
            "1.3.1": "Info and Relationships",
            "1.4.3": "Contrast Minimum",
            "2.1.1": "Keyboard",
            "2.4.4": "Link Purpose",
            "2.4.6": "Headings and Labels",
            "3.3.1": "Error Identification",
            "3.3.2": "Labels or Instructions",
        }
        for crit in sorted(by_criterion.keys()):
            count = by_criterion[crit]
            name = WCAG_NAMES.get(crit, crit)
            st.markdown(f"- **{crit} {name}** — {count} violation{'s' if count != 1 else ''}")

        st.divider()

    # --- Detailed Violation Cards ---
    st.markdown("### Detailed Violations")

    # Separate elements with violations from compliant ones
    violating = [e for e in report["detailed_results"] if e.get("violations")]
    compliant = [e for e in report["detailed_results"] if not e.get("violations")]

    if not violating:
        st.success("No violations found — this page appears compliant with the analyzed criteria.")
    else:
        for elem in violating:
            etype = elem.get("element_type", "element").upper()
            num_issues = len(elem["violations"])
            severity_icon = "🔴" if any(v.get("severity") == "critical" for v in elem["violations"]) else "🟡"

            with st.expander(f"{severity_icon} {etype} — {num_issues} issue{'s' if num_issues != 1 else ''}", expanded=False):
                # Show the element's HTML
                st.markdown("**Element HTML:**")
                st.code(elem.get("html_snippet", ""), language="html")

                for v in elem["violations"]:
                    sev = v.get("severity", "warning").lower()
                    if sev == "critical":
                        sev_color = "#ff4b4b"
                        sev_label = "CRITICAL"
                    elif sev == "warning":
                        sev_color = "#ffa600"
                        sev_label = "WARNING"
                    else:
                        sev_color = "#21c354"
                        sev_label = "PASS"

                    st.markdown(
                        f"""
                        <div class="violation-card">
                            <span class="pill" style="background:{sev_color}22; color:{sev_color}; border:1px solid {sev_color};">
                                {sev_label}
                            </span>
                            <span class="criterion-tag">{v.get('criterion', '')} {v.get('criterion_name', '')}</span>
                            <p style="margin-top:0.75rem;"><strong>Issue:</strong> {v.get('issue', 'N/A')}</p>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    # Current vs Fix code
                    col_cur, col_fix = st.columns(2)
                    with col_cur:
                        st.markdown("**Current (problematic):**")
                        st.code(v.get("current_code", ""), language="html")
                    with col_fix:
                        st.markdown("**Fix (corrected):**")
                        st.code(v.get("fix_code", ""), language="html")

                    st.info(f"**Why this matters:** {v.get('explanation', '')}")
                    st.markdown("---")

    # --- Compliant elements section ---
    if compliant:
        with st.expander(f"🟢 {len(compliant)} compliant element{'s' if len(compliant) != 1 else ''}", expanded=False):
            for elem in compliant:
                st.markdown(f"- `{elem.get('element_type', 'element')}` — {elem.get('html_snippet', '')[:80]}")

# ──────────────────────────────────────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────────────────────────────────────
st.divider()
st.caption(
    "Built for NVIDIA GTC Hackathon — Agents for Impact  |  "
    "Powered by NVIDIA Nemotron + LangGraph  |  "
    "WCAG 2.1 AA Criteria"
)
