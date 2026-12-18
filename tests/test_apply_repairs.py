import json

from lit_ng.apply_repairs import apply


def test_repair_overlay_preserves_ids_and_base(tmp_path):
    base = tmp_path / "base.jsonl"
    repair = tmp_path / "ocr_pages.jsonl"
    output = tmp_path / "repaired.jsonl"
    original = {"page_id":"doc:p1","citation_id":"doc:p1","document_id":"doc","text":"garbled","extraction_method":"pypdf","quality":{}}
    fixed = {"page_id":"doc:p1","text":"Section 1 readable","extraction_method":"tesseract_test","quality":{},"verification_status":"ocr_unverified","ocr_exit_code":0,"garble_score":0}
    base.write_text(json.dumps(original)+"\n",encoding="utf-8")
    repair.write_text(json.dumps(fixed)+"\n",encoding="utf-8")
    summary = apply(base,[repair],output)
    result=json.loads(output.read_text())
    assert result["page_id"] == result["citation_id"] == "doc:p1"
    assert result["text"] == "Section 1 readable"
    assert json.loads(base.read_text())["text"] == "garbled"
    assert summary["repaired_pages"] == 1
