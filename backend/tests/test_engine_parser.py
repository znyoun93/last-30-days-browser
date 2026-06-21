from app.engine.parser import parse_stderr_line


def test_parses_source_result_counts():
    event = parse_stderr_line("✓ Reddit: 15 results")
    assert event == {"type": "source_completed", "source": "reddit", "count": 15}


def test_parses_auto_resolve_subreddits():
    event = parse_stderr_line("[AutoResolve] Subreddits: openclaw, ClaudeCode")
    assert event == {
        "type": "auto_resolve",
        "field": "subreddits",
        "value": "openclaw, ClaudeCode",
    }


def test_parses_research_complete():
    event = parse_stderr_line("✓ Research complete (42.3s) - Reddit: 15 results, HN: 4 results")
    assert event["type"] == "research_complete"
    assert event["elapsedSeconds"] == 42.3
