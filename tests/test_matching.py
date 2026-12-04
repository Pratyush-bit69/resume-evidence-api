from evidence_api.matching import match, skills_in

def test_language_boundaries():
    assert skills_in("JavaScript C# C++ .NET") == {"javascript", "c#", "c++", ".net"}

def test_aspnet_matches_dotnet():
    assert skills_in("Built REST APIs with ASP.NET Core and C#") == {".net", "c#"}
    assert ".net" not in skills_in("Configured a .network interface")

def test_aliases():
    assert skills_in("SKLEARN, postgres, React.js, k8s") == {"scikit-learn", "postgresql", "react", "kubernetes"}

def test_exact_evidence_and_gaps():
    result = match("Python FastAPI Kubernetes", [{"id":"1", "source":"repo/api.py", "text":"Built a Python FastAPI endpoint."}])
    assert result["missing_skills"] == ["kubernetes"]
    assert result["catalog_coverage_percent"] == 66.67
    assert result["evidence"]["fastapi"][0]["source"] == "repo/api.py"

def test_empty_catalog_has_no_misleading_score():
    assert match("A curious problem solver", [])["catalog_coverage_percent"] is None

def test_unknown_skill_is_never_manufactured():
    assert match("Docker Python", [])["supported_skills"] == []

def test_repeated_keywords_do_not_inflate_score():
    assert match("Python Python Docker", [{"id":"1", "source":"demo", "text":"Python"}])["catalog_coverage_percent"] == 50

