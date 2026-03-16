# ♿ WCAG 2.1 AA Accessibility Analyzer

**NVIDIA GTC Hackathon — Agents for Impact**

AI-powered web accessibility analyzer using a 3-agent LangGraph system with NVIDIA Nemotron. Scans any URL for WCAG 2.1 AA compliance violations and provides detailed fix recommendations.

## Architecture

```
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   CRAWLER    │───▶│   ANALYZER   │───▶│   REPORTER   │
│  (Agent 1)   │    │  (Agent 2)   │    │  (Agent 3)   │
│              │    │              │    │              │
│ BeautifulSoup│    │   NVIDIA     │    │  Aggregation │
│ HTML parsing │    │  Nemotron    │    │  & Scoring   │
└──────────────┘    └──────────────┘    └──────────────┘
```

**Agent 1 — Crawler:** Fetches the URL and extracts DOM elements (images, buttons, links, forms, headings) with their HTML snippets, attributes, and surrounding text context.

**Agent 2 — Analyzer:** Sends each element to NVIDIA Nemotron via the OpenAI-compatible API for WCAG 2.1 AA compliance checking across 8 criteria.

**Agent 3 — Reporter:** Aggregates all results into a structured report with scoring, severity counts, per-criterion breakdowns, and detailed violation cards.

## WCAG Criteria Checked

| Criterion | Name | What It Checks |
|-----------|------|----------------|
| 1.1.1 | Non-text Content | Images have meaningful alt text |
| 1.3.1 | Info and Relationships | Semantic HTML structure |
| 1.4.3 | Contrast Minimum | Text contrast ratio ≥ 4.5:1 |
| 2.1.1 | Keyboard | All functionality keyboard accessible |
| 2.4.4 | Link Purpose | Link text describes purpose |
| 2.4.6 | Headings and Labels | Descriptive headings/labels |
| 3.3.1 | Error Identification | Errors described in text |
| 3.3.2 | Labels or Instructions | Form inputs have labels |

## Tech Stack

- **Python 3.11+**
- **Streamlit** — UI framework
- **LangGraph** — Agent orchestration
- **NVIDIA Nemotron** — LLM via NIM API (OpenAI-compatible)
- **BeautifulSoup4** — HTML parsing

## Quick Start

### 1. Clone and install

```bash
git clone <this-repo>
cd wcag-analyzer
pip install -r requirements.txt
```

### 2. Set your NVIDIA API key

Get a free key at [build.nvidia.com](https://build.nvidia.com):

```bash
export NVIDIA_API_KEY="nvapi-your-key-here"
```

Or create `.streamlit/secrets.toml`:
```toml
NVIDIA_API_KEY = "nvapi-your-key-here"
```

### 3. Run locally

```bash
streamlit run app.py
```

### 4. Test with a known-bad page

Use the W3C Bad Accessibility demo:
```
https://www.w3.org/WAI/demos/bad/
```

## Deploy

### Streamlit Community Cloud (Recommended)

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repo, set `app.py` as the main file
4. Add `NVIDIA_API_KEY` in the Secrets section
5. Deploy

### Vercel

Vercel doesn't natively support Streamlit's WebSocket-based server. For Vercel deployment, you would need to wrap the analysis logic in a FastAPI/Flask backend and build a separate frontend. The `vercel.json` in this repo provides a starting scaffold.

## File Structure

```
wcag-analyzer/
├── app.py                  # Streamlit UI
├── wcag_analyzer.py        # LangGraph 3-agent workflow
├── crawler.py              # Web scraping / DOM extraction
├── nemotron_client.py      # NVIDIA NIM API client
├── requirements.txt        # Python dependencies
├── vercel.json             # Vercel config (scaffold)
├── .env.example            # Environment variable template
├── .streamlit/
│   ├── config.toml         # Streamlit theme config
│   └── secrets.toml.example
└── README.md
```

## Scoring

- Start at **100 points**
- Deduct **10 points** per critical violation
- Deduct **5 points** per warning
- Floor at **0**, cap at **100**

## License

Built for the NVIDIA GTC Hackathon — Agents for Impact.
