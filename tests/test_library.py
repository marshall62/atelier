import zipfile

from atelier.library import scan_directory, scan_zip


def make(path, names):
    with zipfile.ZipFile(path, "w") as zf:
        for n in names:
            zf.writestr(n, b"x")


def test_scan_zip_structure(tmp_path):
    z = tmp_path / "Ivy01.zip"
    make(z, ["contact2.jpg", "contact1.jpg", "Ivy002/Ivy002_1.jpg",
             "Ivy001/Ivy001_10.jpg", "Ivy001/Ivy001_2.jpg", "Ivy001/notes.txt",
             "__MACOSX/Ivy001/._x.jpg", "Ivy001/.hidden.jpg"])
    e = scan_zip(z)
    assert e.contact_sheets == ["contact1.jpg", "contact2.jpg"]
    assert [p.name for p in e.poses] == ["Ivy001", "Ivy002"]
    assert e.poses[0].images == ["Ivy001/Ivy001_2.jpg", "Ivy001/Ivy001_10.jpg"]
    assert (e.pose_count, e.image_count) == (2, 3)
    assert e.thumbnail_member == "contact1.jpg"


def test_scan_directory_skips_bad_zip(tmp_path):
    make(tmp_path / "A.zip", ["P1/a.jpg"])
    (tmp_path / "bad.zip").write_text("not a zip")
    assert [e.title for e in scan_directory(tmp_path)] == ["A"]
