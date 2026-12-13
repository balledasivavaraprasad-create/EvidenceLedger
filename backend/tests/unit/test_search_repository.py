from app.repositories.search import build_evidence_search_filter, build_paper_search_filter


def test_search_filter_escapes_regex_metacharacters_and_excludes_retracted_by_default() -> None:
    query = build_paper_search_filter(
        query="Speculative (Decoding) [v2]+",
        year_from=2023,
        year_to=2026,
        include_retracted=False,
    )
    assert query["retraction.is_retracted"] is False
    assert query["year"] == {"$gte": 2023, "$lte": 2026}
    all_title_regexes = [
        clause["title"]["$regex"]
        for and_item in query["$and"]
        for clause in and_item["$or"]
        if "title" in clause
    ]
    assert r"\(Decoding\)" in all_title_regexes
    assert r"\[v2\]\+" in all_title_regexes


def test_evidence_search_filter_combines_execution_facets_safely() -> None:
    query = build_evidence_search_filter(
        query="18.4 ms",
        model_name="LLaMA-3",
        precision="FP8",
        hardware_sku="H100",
        metric_name="TPOT_p50",
        claim_category="latency",
        review_status="schema_checked",
        batch_policy="continuous",
    )
    assert query["conditions.precision"] == "FP8"
    assert query["claim.claim_category"] == "latency"
    assert query["review_history.status"] == "schema_checked"
    assert query["conditions.batch_policy"] == "continuous"
    assert "$and" in query
