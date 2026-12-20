from app.ingest.parse import is_toc_page


def test_toc_tail_page_is_detected():
    raw = "2\n" + "\n".join(f"Section {i} {'.' * 60} {70 + i}" for i in range(5))
    assert is_toc_page(raw)


def test_normal_page_with_a_dotted_blank_is_kept():
    raw = "\n".join(["The bank shall verify the identity of the customer."] * 10) + "\nName: ........ "
    assert not is_toc_page(raw)
