from xml.etree import ElementTree

from scripts import export_erd


def test_erd_marks_single_column_unique_constraints_and_indexes(tmp_path, monkeypatch):
    monkeypatch.setattr(export_erd, "ROOT", tmp_path)
    output = export_erd.render()
    texts = {element.text for element in ElementTree.parse(output).iter()}

    assert "owner_id: bigint [FK,UQ]" in texts
    assert "normalized_name: varchar(240) [UQ]" in texts
