import streamlit as st
from streamlit.components.v1 import html

if "scroll_event" not in st.session_state:
    st.session_state.scroll_event = 0


for i in range(80):
    st.write("Linha", i)


if st.button("Scroll topo"):
    st.session_state.scroll_event += 1


html(
    f"""
    <script>

    const container = window.parent.document.querySelector('[data-testid="stMain"]');

    if(container){{
        container.scrollTo({{
            top: 0,
            behavior: "smooth"
        }});
    }}

    console.log("scroll event", {st.session_state.scroll_event});

    </script>
    """,
    height=0,
)
