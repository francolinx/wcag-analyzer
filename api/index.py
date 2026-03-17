"""
WCAG 2.1 AA Accessibility Analyzer — Vercel Serverless API
"""

import sys
import os

# Ensure the project root is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from wcag_analyzer import build_wcag_graph

app = FastAPI(title="WCAG Analyzer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    url: HttpUrl


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze(req: AnalyzeRequest):
    graph = build_wcag_graph()

    initial_state = {
        "url": str(req.url),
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
        raise HTTPException(status_code=500, detail=f"Analysis failed: {e}")

    if result.get("error"):
        raise HTTPException(status_code=422, detail=result["error"])

    report = result.get("report")
    if not report:
        raise HTTPException(status_code=500, detail="No report generated")

    return report
