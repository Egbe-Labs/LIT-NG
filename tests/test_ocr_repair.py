from lit_ng.ocr_repair import garble_score


def test_garble_score_distinguishes_defective_glyph_stream():
    assert garble_score("Section 1. Pension contributions shall be remitted.") < garble_score("GUVecQ\\_V\\YSU^SU[`]")


def test_empty_ocr_is_maximally_garbled():
    assert garble_score("") == 1.0
