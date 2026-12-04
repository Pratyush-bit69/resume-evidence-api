"""Deterministic matching; scores measure catalog coverage, not hiring odds."""
import re

CATALOG = {
    "python": ["python"], "javascript": ["javascript", "js"],
    "typescript": ["typescript"], "react": ["react", "reactjs", "react.js"],
    "fastapi": ["fastapi"], "flask": ["flask"], "celery": ["celery"],
    "pytest": ["pytest"], "sql": ["sql"], "postgresql": ["postgresql", "postgres"],
    "mysql": ["mysql"], "sqlite": ["sqlite", "sqlite3"],
    "redis": ["redis"], "docker": ["docker"], "kubernetes": ["kubernetes", "k8s"],
    "terraform": ["terraform"], "github actions": ["github actions"],
    "git": ["git"], "aws": ["aws", "amazon web services"],
    "pytorch": ["pytorch"], "scikit-learn": ["scikit-learn", "sklearn"],
    "numpy": ["numpy"], "pandas": ["pandas"], "langchain": ["langchain"],
    "langgraph": ["langgraph"], "rag": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "gdal": ["gdal"], "rasterio": ["rasterio"], "c#": ["c#", "csharp"],
    ".net": [".net", "dotnet"], "java": ["java"], "c++": ["c++"],
}

def _alias_pattern(alias: str) -> str:
    prefix = r"(?<!\.)" if alias.startswith(".") else r"(?<![\w+#.])"
    return prefix + re.escape(alias) + r"(?![\w+#])"

def skills_in(text: str) -> set[str]:
    return {skill for skill, aliases in CATALOG.items() if any(
        re.search(_alias_pattern(alias), text, re.I)
        for alias in aliases)}

def match(job_description: str, evidence: list[dict]) -> dict:
    requested = skills_in(job_description)
    sources = {}
    for item in evidence:
        for skill in skills_in(item["text"]):
            sources.setdefault(skill, []).append({"id": item["id"], "source": item["source"], "text": item["text"]})
    supported = requested.intersection(sources)
    return {
        "requested_skills": sorted(requested),
        "supported_skills": sorted(supported),
        "missing_skills": sorted(requested - supported),
        "catalog_coverage_percent": round(100 * len(supported) / len(requested), 2) if requested else None,
        "evidence": {skill: sources[skill] for skill in sorted(supported)},
        "limitations": "Catalog keyword overlap only. Supplied evidence is user-authored and not independently verified. Negation, proficiency, years, and required/preferred distinctions need human review. This is not an ATS score or hiring probability.",
    }

