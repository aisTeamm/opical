from worker.stt.azure import parse_segments


def _seg(display: str, words: list[tuple[str, int, int, float]], fluency: float) -> dict:
    return {
        "NBest": [
            {
                "Display": display,
                "PronunciationAssessment": {"AccuracyScore": 90.0, "FluencyScore": fluency},
                "Words": [
                    {
                        "Word": w,
                        "Offset": start * 10_000,
                        "Duration": dur * 10_000,
                        "PronunciationAssessment": {"AccuracyScore": acc},
                    }
                    for w, start, dur, acc in words
                ],
            }
        ]
    }


RAW = [
    _seg("I usually go hiking.", [("i", 0, 200, 95.0), ("usually", 300, 400, 80.0),
                                  ("go", 800, 200, 90.0), ("hiking", 1100, 500, 85.0)], 80.0),
    _seg("It's fun.", [("it's", 5000, 300, 70.0), ("fun", 5400, 300, 60.0)], 50.0),
]


def test_parse_words_ticks_to_ms() -> None:
    r = parse_segments(RAW)
    assert r.text == "I usually go hiking. It's fun."
    assert [w.w for w in r.words] == ["i", "usually", "go", "hiking", "it's", "fun"]
    assert (r.words[1].start_ms, r.words[1].end_ms, r.words[1].accuracy) == (300, 700, 80.0)


def test_parse_scores_weighted_by_word_count() -> None:
    # (80*4 + 50*2) / 6 = 70.0
    assert parse_segments(RAW).scores == {"AccuracyScore": 90.0, "FluencyScore": 70.0}


def test_parse_empty() -> None:
    r = parse_segments([])
    assert (r.text, r.words, r.scores) == ("", [], {})
