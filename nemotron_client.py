"""
NVIDIA Nemotron Client - Handles all LLM calls to the NVIDIA NIM API.

Uses the OpenAI-compatible API at integrate.api.nvidia.com.
Primary model: nvidia/nemotron-4-340b-instruct
Fallback model: nvidia/llama-3.1-nemotron-70b-instruct
"""

import json
import os
import re
from typing import Dict, Optional

from openai import OpenAI


# ---------------------------------------------------------------------------
# Model configuration
# ---------------------------------------------------------------------------
PRIMARY_MODEL = "nvidia/nemotron-4-340b-instruct"
FALLBACK_MODEL = "nvidia/llama-3.1-nemotron-70b-instruct"

WCAG_PROMPT_TEMPLATE = """You are an expert web accessibility auditor. Analyze this HTML element for WCAG 2.1 AA compliance.

ELEMENT HTML:
{element_html}

ELEMENT TYPE: {element_type}
TAG: {tag}
ATTRIBUTES: {attributes}
SURROUNDING CONTEXT: {context}

Check ALL applicable WCAG 2.1 AA criteria from this list:
- 1.1.1 Non-text Content: Images must have meaningful alt text (not empty, not decorative placeholder)
- 1.3.1 Info and Relationships: Structure must be programmatically determinable (proper use of semantic HTML, labels associated with inputs, table headers)
- 1.4.3 Contrast Minimum: Text contrast ratio must be >= 4.5:1 for normal text (>= 3:1 for large text >= 18pt or 14pt bold)
- 2.1.1 Keyboard: All functionality must be operable via keyboard (no mouse-only handlers without keyboard equivalents)
- 2.4.4 Link Purpose: Link purpose must be determinable from the link text alone or from context (avoid "click here", "read more" without context)
- 2.4.6 Headings and Labels: Headings and labels must describe topic or purpose
- 3.3.1 Error Identification: If an input error is detected, the error must be described to the user in text
- 3.3.2 Labels or Instructions: Form inputs must have visible labels or instructions

For each violation found, provide:
- The WCAG criterion number and name
- Severity: "critical" (blocks access entirely), "warning" (degrades experience), or "pass" (compliant)
- A clear description of the issue
- The current problematic HTML
- Corrected HTML that fixes the issue
- An explanation of why this matters for users with disabilities

Return ONLY valid JSON in this exact format:
{{
  "element_type": "{element_type}",
  "wcag_criteria_checked": ["1.1.1", "1.3.1", ...],
  "violations": [
    {{
      "criterion": "1.1.1",
      "criterion_name": "Non-text Content",
      "severity": "critical",
      "issue": "Image has no alt attribute",
      "current_code": "<img src=\\"logo.png\\">",
      "fix_code": "<img src=\\"logo.png\\" alt=\\"Company logo\\">",
      "explanation": "Screen readers cannot convey the content of images without alt text, making them invisible to blind users."
    }}
  ],
  "compliant": false
}}

If the element is fully compliant, return an empty violations array and "compliant": true.
Return ONLY the JSON object — no markdown fences, no extra text."""


def get_nemotron_client() -> OpenAI:
    """Create an OpenAI-compatible client pointed at the NVIDIA NIM API."""
    api_key = os.getenv("NVIDIA_API_KEY", "")

    # Also check Streamlit secrets (for Streamlit Community Cloud deployment)
    if not api_key:
        try:
            import streamlit as st
            api_key = st.secrets.get("NVIDIA_API_KEY", "")
        except Exception:
            pass

    if not api_key:
        raise RuntimeError(
            "NVIDIA_API_KEY environment variable is not set. "
            "Get a free key at https://build.nvidia.com"
        )
    return OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )


def analyze_with_nemotron(
    element_html: str,
    element_type: str,
    tag: str,
    attributes: Dict,
    context: str,
    model: Optional[str] = None,
) -> Dict:
    """
    Send a single element to NVIDIA Nemotron for WCAG analysis.

    Returns a dict with keys: element_type, wcag_criteria_checked, violations, compliant.
    """
    client = get_nemotron_client()
    chosen_model = model or PRIMARY_MODEL

    prompt = WCAG_PROMPT_TEMPLATE.format(
        element_html=element_html,
        element_type=element_type,
        tag=tag,
        attributes=json.dumps(attributes),
        context=context,
    )

    try:
        response = client.chat.completions.create(
            model=chosen_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a WCAG 2.1 AA accessibility expert. "
                        "Always respond with valid JSON only."
                    ),
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=2048,
            top_p=0.9,
        )
    except Exception as e:
        # If primary model fails (deprecated), try fallback
        if chosen_model == PRIMARY_MODEL:
            try:
                response = client.chat.completions.create(
                    model=FALLBACK_MODEL,
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a WCAG 2.1 AA accessibility expert. "
                                "Always respond with valid JSON only."
                            ),
                        },
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.2,
                    max_tokens=2048,
                    top_p=0.9,
                )
            except Exception as fallback_err:
                return _empty_result(element_type, str(fallback_err))
        else:
            return _empty_result(element_type, str(e))

    raw = response.choices[0].message.content or ""
    return _parse_llm_response(raw, element_type)


def _parse_llm_response(raw: str, element_type: str) -> Dict:
    """Parse the LLM JSON response, handling common formatting issues."""
    cleaned = raw.strip()

    # Remove markdown code fences: ```json ... ``` or ``` ... ```
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first line (```json or ```)
        lines = lines[1:]
        # Remove last line if it's ```
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        result = json.loads(cleaned)
        # Ensure required keys exist
        result.setdefault("element_type", element_type)
        result.setdefault("wcag_criteria_checked", [])
        result.setdefault("violations", [])
        result.setdefault("compliant", len(result["violations"]) == 0)
        return result
    except json.JSONDecodeError:
        # Try to extract JSON object from the response
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group())
                result.setdefault("element_type", element_type)
                result.setdefault("wcag_criteria_checked", [])
                result.setdefault("violations", [])
                result.setdefault("compliant", len(result["violations"]) == 0)
                return result
            except json.JSONDecodeError:
                pass
        return _empty_result(element_type, "Failed to parse LLM response")


def _empty_result(element_type: str, error: str = "") -> Dict:
    """Return a safe empty result when parsing fails."""
    return {
        "element_type": element_type,
        "wcag_criteria_checked": [],
        "violations": [],
        "compliant": True,
        "_error": error,
    }
