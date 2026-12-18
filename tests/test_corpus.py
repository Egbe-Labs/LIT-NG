from lit_ng.corpus import Candidate, classify, deduplicate, quality_metrics, stable_ids


def candidate(name: str, digest: str) -> Candidate:
    return Candidate("test", name, name, name, name, "Act", "enacted_status_unverified", "2020", "test", sha256=digest)


def test_bill_is_never_silently_treated_as_law():
    category, status, year, basis = classify("Constitution Sixth Alteration Bill, 2024", "Legislation/Bills/x.pdf")
    assert (category, status, year, basis) == ("Bill", "proposed", "2024", "title_year")


def test_misspelled_sixth_alteration_uses_curated_bill_metadata():
    from lit_ng.corpus import SUPPLEMENTAL_METADATA

    assert SUPPLEMENTAL_METADATA["Constitution 6th Allteration.pdf"][1:] == ("Bill", "proposed")


def test_legislative_year_comes_from_title_not_upload_path():
    assert classify("Example Act, 2019", "Legislation/Acts/2026/example.pdf")[2] == "2019"


def test_exact_duplicate_is_excluded_deterministically():
    first, second = candidate("a.pdf", "abc"), candidate("b.pdf", "abc")
    deduplicate([first, second])
    assert first.included
    assert not second.included
    assert second.decision == "excluded_exact_duplicate"


def test_stable_id_depends_on_identity_and_content():
    item = candidate("Example Act, 2020", "a" * 64)
    stable_ids([item])
    assert item.document_id == "ng-act-2020-example-act-2020-aaaaaaaaaa"


def test_quality_flags_blank_page_for_ocr():
    metrics = quality_metrics("", 500_000)
    assert metrics["requires_ocr"] is True


def test_quality_flags_control_characters_as_encoding_problem():
    metrics = quality_metrics("A" * 100 + "\x00", 10_000)
    assert metrics["suspicious_encoding"] is True

