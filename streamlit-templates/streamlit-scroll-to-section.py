import streamlit as st
from streamlit.components.v1 import html

if "scroll_event" not in st.session_state:
    st.session_state.scroll_event = 0

if "target" not in st.session_state:
    st.session_state.target = "block1"


st.title("Teste scroll para elementos")


# conteúdo grande
for i in range(30):
    st.write("linha", i)


st.markdown('<div id="block1"></div>', unsafe_allow_html=True)
st.header("Bloco 1")

for i in range(30):
    st.write("conteúdo bloco 1", i)

# botões
col1, col2, col3 = st.columns(3)

with col1:
    if st.button("Ir para bloco 1"):
        st.session_state.target = "block1"
        st.session_state.scroll_event += 1

with col2:
    if st.button("Ir para bloco 2"):
        st.session_state.target = "block2"
        st.session_state.scroll_event += 1

with col3:
    if st.button("Ir para bloco 3"):
        st.session_state.target = "block3"
        st.session_state.scroll_event += 1

st.markdown('<div id="block2"></div>', unsafe_allow_html=True)
st.header("Bloco 2")

for i in range(30):
    st.write("conteúdo bloco 2", i)


st.markdown('<div id="block3"></div>', unsafe_allow_html=True)
st.header("Bloco 3")

for i in range(30):
    st.write("conteúdo bloco 3", i)


# JS scroll
html(
    f"""
<script>

const container = window.parent.document.querySelector('[data-testid="stMain"]');

const target = window.parent.document.getElementById("{st.session_state.target}");

if(container && target) {{

    const rect = target.getBoundingClientRect();

    const offset = rect.top + container.scrollTop - 120;

    container.scrollTo({{
        top: offset,
        behavior: "smooth"
    }});

}}

console.log("scroll event", {st.session_state.scroll_event});

</script>
""",
    height=0,
)


html(
    """
<script>

const parentDoc = window.parent.document;

const player = parentDoc.querySelector('section[data-testid="stMain"] div[data-testid="stHorizontalBlock"]:first-of-type');

const container = parentDoc.querySelector('[data-testid="stMain"]');

if(player && container){

    const initialTop = player.getBoundingClientRect().top + container.scrollTop;

    /*
    Guard clause para evitar múltiplos listeners de scroll.

    Como o Streamlit funciona:
    - Em um rerun, o Python script executa novamente.
    - O DOM principal (React app) normalmente NÃO é recriado.
    - Porém componentes criados com `components.html()` vivem dentro de um iframe.
    - Esse iframe pode ser recriado em alguns reruns dependendo do reconciliation do React.

    Se o iframe for recriado, o script dentro dele roda novamente e poderia executar
    `container.addEventListener("scroll", ...)` outra vez.

    Isso criaria múltiplos listeners de scroll no mesmo elemento, causando:
    - logs duplicados
    - comportamento inconsistente de sticky
    - degradação de performance

    Para evitar isso salvamos um flag no `window.parent`, que é o contexto da página
    principal (fora do iframe). Assim, mesmo que o iframe seja recriado, conseguimos
    detectar que o listener já foi registrado.

    Observação:
    No layout atual do app o iframe não está sendo recriado em reruns simples,
    então o listener aparece apenas uma vez. Porém mudanças estruturais como:

    - mover a posição do `components.html()` no layout
    - alterar a árvore de elementos antes dele
    - adicionar/remover containers
    - mudar keys de widgets

    podem fazer o React descartar e recriar o iframe, o que executaria o script novamente.

    Por isso a guard clause é mantida como proteção defensiva.
    */

    if(!window.parent.stickyInitialized){
        window.parent.stickyInitialized = true;

        container.addEventListener("scroll", () => {


            if(container.scrollTop > initialTop - 80){
                console.log("fixed");
                player.style.position = "fixed";
                player.style.top = "60px";
                player.style.zIndex = "9999";
                player.style.width = "min(704px, 100%)";

            } else {
                console.log("relative");
                player.style.position = "relative";
                player.style.top = "auto";

            }

        });
    }

}

</script>
""",
    height=0,
)
