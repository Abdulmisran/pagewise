from pdfutil import make_pdf

PAGES = [
    "Remote work is allowed up to three days per week.",
    "Full-time employees receive 25 days of paid vacation per year.",
    "Expense reports are due within 30 days of purchase.",
]


def upload(client, name="handbook.pdf", pages=PAGES):
    return client.post("/documents", files={"file": (name, make_pdf(pages), "application/pdf")})


def test_upload_then_ask_cites_the_right_page(client):
    r = upload(client)
    assert r.status_code == 201 and r.json()["n_pages"] == 3
    a = client.post("/ask", json={"question": "How many vacation days do employees get?"}).json()
    assert a["mode"] == "extractive"
    assert a["sources"][0]["page"] == 2
    assert "25 days" in a["answer"]


def test_search_can_be_limited_to_chosen_documents(client):
    first = upload(client, "a.pdf").json()["id"]
    upload(client, "b.pdf", ["Vacation is 30 days in the second handbook."])
    a = client.post("/ask", json={"question": "vacation days", "doc_ids": [first]}).json()
    assert {s["doc_id"] for s in a["sources"]} == {first}


def test_no_relevant_passage(client):
    upload(client)
    a = client.post("/ask", json={"question": "quantum chromodynamics"}).json()
    assert a["mode"] == "none" and a["sources"] == []


def test_ask_with_empty_library(client):
    assert client.post("/ask", json={"question": "anything at all"}).json()["mode"] == "none"


def test_delete_document(client):
    doc_id = upload(client).json()["id"]
    assert client.delete(f"/documents/{doc_id}").status_code == 204
    assert client.get("/documents").json() == []
    assert client.delete(f"/documents/{doc_id}").status_code == 404


def test_rejects_bad_files(client):
    assert client.post("/documents", files={"file": ("x.exe", b"MZ", "application/octet-stream")}).status_code == 422
    assert client.post("/documents", files={"file": ("bad.pdf", b"not a pdf", "application/pdf")}).status_code == 422
