import pandas as pd
import streamlit as st

from green_routes.register import FIELDS, LAYERS, footfall_verdict

st.set_page_config(page_title="Green routes, Eindhoven", layout="wide")
st.title("Green routes, Eindhoven: data register")
st.caption(
    "Screening tool to choose where to investigate first. Scores built from proxies are not "
    "measured footfall, confirmed public access, construction costs or proven ecological benefit."
)

st.subheader("Layers")
table = pd.DataFrame(LAYERS)[["id", *FIELDS]]
st.dataframe(table, hide_index=True, width="stretch")

st.subheader("Footfall and traffic counts")
verdict = footfall_verdict()
st.markdown(f"**Downloadable counts available: {verdict['answer']}.** {verdict['detail']}")
st.markdown(f"Source checked: {verdict['source_checked']}")
