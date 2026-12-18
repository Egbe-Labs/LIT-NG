from lit_ng.sections import build, parse_page


def test_section_parser_preserves_page_and_stable_subsection_ids():
    page = {"document_id":"doc","title":"Demo Act","page":5,"page_id":"doc:p5","citation_id":"doc:p5","text":"214 . Police service\n(1) There shall be a service.\n(2) It shall act.\n215 . Command\n(1) The head commands."}
    records = parse_page(page)
    assert [record["section_id"] for record in records] == ["doc:s214", "doc:s215"]
    assert records[0]["citation_id"] == "doc:p5"
    assert records[0]["subsection_ids"] == ["doc:s214:sub1", "doc:s214:sub2"]


def test_year_is_not_parsed_as_section():
    page = {"document_id":"doc","title":"Demo","page":1,"page_id":"doc:p1","citation_id":"doc:p1","text":"2025 . Gazette year\n1 . Short title and commencement"}
    assert [record["section"] for record in parse_page(page)] == ["1"]


def test_garbled_heading_is_rejected():
    page = {"document_id":"doc","title":"Demo","page":1,"page_id":"doc:p1","citation_id":"doc:p1","text":"1 . GUVecQ\\_V\\YSU^SU(\nGarbled body"}
    assert parse_page(page) == []


def test_known_defective_pra_2014_is_not_promoted_to_section_evidence():
    page = {"document_id":"pra","title":"Pension Reform Act 2014","page":1,"page_id":"pra:p1","citation_id":"pra:p1","text":"1 . Apparently readable heading\nText"}
    assert parse_page(page) == []


def test_ocr_comma_after_section_number_is_supported():
    page = {"document_id":"pra","title":"Pension Reform Act 2014","page":8,"page_id":"pra:p8","citation_id":"pra:p8","extraction_method":"tesseract_test","text":"4, (1) The contribution shall be made.\n(a) ten per cent."}
    assert parse_page(page)[0]["section"] == "4"
