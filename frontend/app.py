import os
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="FactFinder AI", layout="wide")
st.title("FactFinder AI — Citation-Based Research")

with st.sidebar:
    st.header("Settings")
    api_url = st.text_input("Backend URL", API_URL)
    max_pages = st.slider("Max pages", 2, 20, 8)
    use_llm = st.checkbox("Use LLM synthesis (requires API key in backend)", False)
    language = st.selectbox(
        "Language",
        options=["english", "hindi", "marathi"],
        format_func=lambda x: {"english": "English", "hindi": "हिंदी (Hindi)", "marathi": "मराठी (Marathi)"}[x]
    )

query = st.text_input("Enter a research question")
run = st.button("Run Research")

if run and query.strip():
    with st.status("Researching...", expanded=True) as status:
        st.write("Sending request to backend")
        try:
            resp = requests.post(f"{api_url}/research", json={
                "query": query,
                "max_pages": int(max_pages),
                "use_llm": bool(use_llm),
                "language": language
            }, timeout=120)
            resp.raise_for_status()
            data = resp.json()
            status.update(label="Completed", state="complete")
        except Exception as e:
            status.update(label="Failed", state="error")
            st.error(str(e))
            data = None

    if data:
        st.subheader("Answer")
        st.write(data.get("answer", ""))

        st.subheader("Citations")
        for c in data.get("citations", []):
            st.markdown(f"[^{c['id']}] {c['title']} — {c['url']}")
            if c.get('snippet'):
                with st.expander("Snippet"):
                    st.write(c['snippet'])

        if st.download_button("Export Markdown", data=f"# {query}\n\n{data.get('answer','')}\n\n## References\n" + "\n".join([f"[^{c['id']}] {c['title']} — {c['url']}" for c in data.get('citations', [])]), file_name="factfinder.md"):
            pass

else:
    st.info("Enter a question and click Run Research.")
