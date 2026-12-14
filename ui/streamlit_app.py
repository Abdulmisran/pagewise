import os
from pathlib import Path

import httpx
import streamlit as st

API = os.getenv("PAGEWISE_API_URL", "http://127.0.0.1:8000")
SAMPLE = Path(__file__).resolve().parent.parent / "samples" / "northwind_handbook.pdf"

st.set_page_config(page_title="Pagewise", layout="wide")


def call(method: str, path: str, **kwargs):
    """Returns (data, error_message). Stops the page if the API is unreachable."""
    try:
        r = httpx.request(method, API + path, timeout=120, **kwargs)
    except httpx.HTTPError:
        st.error(f"Can't reach the Pagewise API at {API}. Start everything with `python run.py`.")
        st.stop()
    if r.status_code >= 400:
        try:
            return None, r.json().get("detail", r.text)
        except ValueError:
            return None, r.text
    return (r.json() if r.content else None), None


def show(text: str) -> str:
    return text.replace("$", "\\$")  # stop document text being rendered as math


def render(message: dict) -> None:
    st.markdown(show(message["content"]))
    if message["role"] != "assistant":
        return
    labels = {"claude": "Written by Claude from the sources below",
              "extractive": "Best matching sentences (add an API key for written answers)"}
    if message.get("mode") in labels:
        st.caption(labels[message["mode"]])
    if message.get("warning"):
        st.warning(message["warning"])
    if message.get("sources"):
        with st.expander(f"Sources ({len(message['sources'])})"):
            for s in message["sources"]:
                st.markdown(f"**[{s['n']}] {s['document']}, page {s['page']}**  ·  relevance {s['score']:.2f}")
                st.text(s["text"])


st.session_state.setdefault("messages", [])
st.session_state.setdefault("uploader_key", 0)

health, _ = call("GET", "/health")
docs, _ = call("GET", "/documents")

with st.sidebar:
    st.title("Pagewise")
    st.caption("Ask your documents. Every answer cites its page.")
    st.caption(f"Search: {health['search']}  ·  Answers: {health['answers']}"
               + (f" ({health['model']})" if health["model"] else ""))
    st.divider()

    files = st.file_uploader("Add documents", type=["pdf", "txt", "md"], accept_multiple_files=True,
                             key=f"uploader_{st.session_state.uploader_key}")
    if files and st.button("Add to library", type="primary"):
        for f in files:
            with st.spinner(f"Reading {f.name}..."):
                _, err = call("POST", "/documents", files={"file": (f.name, f.getvalue(), f.type)})
            st.error(f"{f.name}: {err}") if err else st.success(f"Added {f.name}")
        st.session_state.uploader_key += 1
        st.rerun()

    if not docs and SAMPLE.exists() and st.button("Load the sample handbook"):
        call("POST", "/documents", files={"file": (SAMPLE.name, SAMPLE.read_bytes(), "application/pdf")})
        st.rerun()

    selected = []
    if docs:
        st.subheader("Library")
        selected = st.multiselect("Search in", [d["id"] for d in docs], default=[d["id"] for d in docs],
                                  format_func=lambda i: next(d["name"] for d in docs if d["id"] == i))
        for d in docs:
            a, b = st.columns([4, 1])
            a.caption(f"{d['name']}  ·  {d['n_pages']} pages")
            if b.button("✕", key=f"del_{d['id']}", help="Remove this document"):
                call("DELETE", f"/documents/{d['id']}")
                st.rerun()
    if st.session_state.messages and st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

if not docs:
    st.header("Ask questions about your documents")
    st.write("Add a PDF in the sidebar, or load the sample handbook, then ask a question. "
             "You'll get an answer and the exact pages it came from.")
    st.stop()

if not st.session_state.messages:
    st.caption("Try: “How many vacation days do new employees get?” (with the sample handbook)")

for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        render(m)

if question := st.chat_input("Ask about your documents"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(show(question))
    with st.chat_message("assistant"):
        with st.spinner("Searching..."):
            data, err = call("POST", "/ask", json={"question": question, "doc_ids": selected or None})
        reply = ({"role": "assistant", "content": f"Something went wrong: {err}"} if err
                 else {"role": "assistant", "content": data["answer"], "mode": data["mode"],
                       "warning": data["warning"], "sources": data["sources"]})
        render(reply)
    st.session_state.messages.append(reply)
