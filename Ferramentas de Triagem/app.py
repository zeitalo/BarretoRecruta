import streamlit as st
from PyPDF2 import PdfReader
from pathlib import Path
import re
import unicodedata

st.set_page_config(
    page_title="Barreto Recruta",
    page_icon="favicon-a.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "page" not in st.session_state:
    st.session_state.page = "inicio"

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
TALENT_BANK_FOLDER = REPOSITORY_ROOT / "Banco_de_Talentos"
TALENT_BANK_FOLDER.mkdir(parents=True, exist_ok=True)


def normalize_text(text):
    return "".join(
        character for character in unicodedata.normalize("NFKD", text.lower())
        if not unicodedata.combining(character)
    )


def render_topbar():
    st.markdown(
        """
        <div class="topbar">
            <div class="brand">
                <div class="brand-mark">A</div>
                <div class="brand-name">Barreto Recruta</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def safe_pdf_name(original_name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", Path(original_name).name).strip("._")
    if not name:
        name = "curriculo.pdf"
    return name if name.lower().endswith(".pdf") else f"{name}.pdf"


def available_pdf_name(original_name):
    safe_name = safe_pdf_name(original_name)
    destination = TALENT_BANK_FOLDER / safe_name
    if not destination.exists():
        return destination

    stem = destination.stem
    counter = 1
    while True:
        destination = TALENT_BANK_FOLDER / f"{stem}_{counter}.pdf"
        if not destination.exists():
            return destination
        counter += 1


def render_banco_curriculos_page():
    st.markdown("## Banco de currículos")
    st.write("Adicione currículos em PDF ao banco de talentos da Barreto Recruta.")

    uploaded_files = st.file_uploader(
        "Selecione os currículos em PDF",
        type=["pdf"],
        accept_multiple_files=True,
        help="Somente arquivos com extensão .pdf são permitidos.",
    )

    if uploaded_files:
        if st.button("Adicionar ao Banco de Talentos", type="primary", use_container_width=True):
            saved = 0
            rejected = []

            for uploaded_file in uploaded_files:
                if not uploaded_file.name.lower().endswith(".pdf"):
                    rejected.append(uploaded_file.name)
                    continue

                destination = available_pdf_name(uploaded_file.name)
                destination.write_bytes(uploaded_file.getbuffer())
                saved += 1

            if saved:
                st.success(f"{saved} currículo(s) salvo(s) na pasta Banco_de_Talentos.")
            if rejected:
                st.warning("Arquivos ignorados por não serem PDF: " + ", ".join(rejected))

    st.markdown("### Currículos cadastrados")
    pdf_files = sorted(
        (path for path in TALENT_BANK_FOLDER.glob("*.pdf") if path.is_file()),
        key=lambda path: path.name.lower(),
    )

    if not pdf_files:
        st.info("Nenhum currículo foi cadastrado ainda.")
        return

    st.caption(f"{len(pdf_files)} currículo(s) armazenado(s)")
    for pdf_file in pdf_files:
        with st.container(border=True):
            name_column, download_column, delete_column = st.columns([5, 2, 1])
            name_column.markdown(f"**{pdf_file.name}**")
            download_column.download_button(
                "Baixar",
                data=pdf_file.read_bytes(),
                file_name=pdf_file.name,
                mime="application/pdf",
                key=f"download_{pdf_file.name}",
                use_container_width=True,
            )
            if delete_column.button("Excluir", key=f"delete_{pdf_file.name}", use_container_width=True):
                pdf_file.unlink()
                st.rerun()


def go_to_home():
    st.session_state.page = "inicio"
    st.session_state.sidebar_application = "Página inicial"


def change_page_from_sidebar():
    page_by_application = {
        "Página inicial": "inicio",
        "Banco de currículos": "banco_curriculos",
        "Triagem de currículos": "curriculos",
        "Teste DISC": "disc",
    }
    st.session_state.page = page_by_application.get(
        st.session_state.sidebar_application,
        "placeholder",
    )


def render_curriculo_page():
    render_topbar()
    st.button(
        "← Voltar ao início",
        key="back_curriculos",
        on_click=go_to_home,
    )

    st.markdown("## Triagem de currículos")
    st.write("Envie vários currículos em PDF e informe os termos que devem ser encontrados.")

    files = st.file_uploader(
        "Selecione os currículos",
        type="pdf",
        accept_multiple_files=True,
    )
    keywords = st.text_input(
        "Palavras-chave",
        placeholder="Ex.: enfermagem, gestão, Excel, atendimento",
    )

    if st.button("Analisar currículos", type="primary", use_container_width=True):
        if not files:
            st.warning("Selecione pelo menos um currículo em PDF.")
        elif not keywords.strip():
            st.warning("Informe pelo menos uma palavra-chave.")
        else:
            terms = [term.strip() for term in keywords.split(",") if term.strip()]
            results = []

            for uploaded_file in files:
                try:
                    reader = PdfReader(uploaded_file)
                    text = "\n".join(page.extract_text() or "" for page in reader.pages)
                    normalized = normalize_text(text)
                    matches = [term for term in terms if normalize_text(term) in normalized]
                    score = int((len(matches) / len(terms)) * 100)
                    results.append({
                        "Candidato": uploaded_file.name,
                        "Compatibilidade": score,
                        "Palavras encontradas": ", ".join(matches) if matches else "Nenhuma",
                    })
                except Exception:
                    results.append({
                        "Candidato": uploaded_file.name,
                        "Compatibilidade": 0,
                        "Palavras encontradas": "Não foi possível ler o PDF",
                    })

            results.sort(key=lambda result: result["Compatibilidade"], reverse=True)
            st.success(f"{len(results)} currículo(s) analisado(s).")
            for result in results:
                with st.container(border=True):
                    c1, c2 = st.columns([3, 1])
                    c1.markdown(f"**{result['Candidato']}**")
                    c1.caption(result["Palavras encontradas"])
                    c2.metric("Compatibilidade", f"{result['Compatibilidade']}%")


def render_disc_page():
    render_topbar()
    st.button(
        "← Voltar ao início",
        key="back_disc",
        on_click=go_to_home,
    )

    st.markdown("## Teste DISC")
    st.write("Responda às afirmações de acordo com o que mais representa seu comportamento profissional.")

    questions = [
        ("Em decisões importantes, costumo agir com rapidez e assumir desafios.", "D"),
        ("Gosto de motivar outras pessoas e criar um ambiente positivo.", "I"),
        ("Prefiro ambientes estáveis, previsíveis e com processos claros.", "S"),
        ("Tenho atenção aos detalhes e sigo regras e padrões com cuidado.", "C"),
        ("Assumo a liderança diante de um problema sem hesitar.", "D"),
        ("Consigo conversar com facilidade com pessoas diferentes.", "I"),
        ("Ajudo a manter a calma e a harmonia da equipe.", "S"),
        ("Preciso analisar dados e fatos antes de concluir uma decisão.", "C"),
        ("Prefiro resultados práticos mesmo que seja necessário correr riscos.", "D"),
        ("Busco reconhecimento e novas oportunidades de relacionamento.", "I"),
        ("Sou paciente com mudanças gradativas e rotinas consistentes.", "S"),
        ("Tenho facilidade para revisar informações e encontrar erros.", "C"),
    ]

    answers = []
    for index, (question, profile) in enumerate(questions, start=1):
        answers.append(st.radio(
            f"{index}. {question}",
            ["Nada a ver", "Pouco", "Moderadamente", "Muito", "Completamente"],
            key=f"disc_{index}",
            horizontal=True,
        ) and profile)

    if st.button("Ver meu resultado DISC", type="primary", use_container_width=True):
        scores = {"D": 0, "I": 0, "S": 0, "C": 0}
        levels = ["Nada a ver", "Pouco", "Moderadamente", "Muito", "Completamente"]

        for index, (_, profile) in enumerate(questions):
            level = st.session_state[f"disc_{index + 1}"]
            scores[profile] += levels.index(level) + 1

        dominant = max(scores, key=scores.get)
        names = {
            "D": "Dominância",
            "I": "Influência",
            "S": "Estabilidade",
            "C": "Conformidade",
        }
        descriptions = {
            "D": "Direto, determinado e orientado a resultados.",
            "I": "Comunicação aberta, entusiasmo e facilidade de relacionamento.",
            "S": "Lealdade, cooperação, paciência e consistência.",
            "C": "Precisão, organização, análise e atenção às regras.",
        }

        st.markdown("### Resultado principal")
        st.success(f"{dominant} - {names[dominant]}")
        st.write(descriptions[dominant])

        for profile, score in scores.items():
            st.write(f"**{profile} - {names[profile]}**")
            st.progress(score / 15)

        st.markdown("### Resumo das personalidades")

        summaries = {
            "D": {
                "summary": "Age com rapidez, busca desafios e assume a liderança para alcançar resultados.",
                "strengths": "Determinação, iniciativa e foco em objetivos.",
                "attention": "Pode parecer impaciente ou pouco aberto a opiniões.",
            },
            "I": {
                "summary": "Comunica-se com facilidade, demonstra entusiasmo e gosta de influenciar pessoas.",
                "strengths": "Relacionamento, persuasão e otimismo.",
                "attention": "Pode dispersar-se ou deixar detalhes de planejamento em segundo plano.",
            },
            "S": {
                "summary": "Valoriza relações de confiança, cooperação e ambientes estáveis.",
                "strengths": "Paciência, lealdade, apoio e consistência.",
                "attention": "Pode resistir a mudanças bruscas ou evitar conflitos necessários.",
            },
            "C": {
                "summary": "Analisa informações, busca precisão e segue padrões com atenção aos detalhes.",
                "strengths": "Organização, qualidade, planejamento e análise.",
                "attention": "Pode gastar muito tempo buscando certezas ou parecer excessivamente crítico.",
            },
        }

        for profile in ("D", "I", "S", "C"):
            item = summaries[profile]
            with st.container(border=True):
                st.markdown(f"**{profile} - {names[profile]}**")
                st.write(item["summary"])
                st.caption(f"Principais pontos fortes: {item['strengths']}")
                st.caption(f"Pontos a observar: {item['attention']}")

        st.info("Use uma captura de tela deste resultado e envie para Assíria Barreto.")


st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@700;800&display=swap');

        :html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
        .stApp { background: #f7f4f1; }
        #MainMenu, footer, header { visibility: hidden; }
        .block-container { max-width: 1100px; padding: 38px 32px 60px; }

        [data-testid="stSidebar"] {
            background: #fffdfa;
            border-right: 1px solid #e9e1da;
        }
        [data-testid="stSidebar"] > div:first-child { padding-top: 24px; }
        [data-testid="stSidebar"] [role="radiogroup"] label {
            border-radius: 7px;
            padding: 7px 10px;
            margin: 2px 0;
            color: #684938;
        }
        [data-testid="stSidebar"] [role="radiogroup"] label[data-selected="true"] {
            background: #f1e5dc;
        }

        .topbar {
            display: flex; align-items: center; justify-content: space-between;
            margin-bottom: 34px;
        }
        .brand { display: flex; align-items: center; gap: 12px; }
        .brand-mark {
            width: 43px; height: 43px; border-radius: 8px;
            display: grid; place-items: center; background: #a4653a; color: white;
            font-family: 'Manrope', sans-serif; font-size: 16px; font-weight: 800;
        }
        .brand-name { font-family: 'Manrope', sans-serif; font-size: 19px; font-weight: 800; color: #74452d; }
        .top-actions { display: flex; align-items: center; gap: 12px; }
        .profile {
            display: flex; align-items: center; gap: 9px; color: #53615d;
            font-size: 14px; font-weight: 600;
        }
        .profile-dot {
            width: 36px; height: 36px; border-radius: 50%;
            display: grid; place-items: center; background: #eddcce; color: #74452d;
            font-weight: 800;
        }

        .welcome {
            background: #a4653a;
            border-radius: 8px;
            min-height: 178px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding: 30px 36px;
            margin-bottom: 26px;
            overflow: hidden;
            position: relative;
        }
        .welcome::after {
            content: ''; position: absolute; right: -50px; top: -85px;
            width: 270px; height: 270px; border: 42px solid rgba(255,255,255,.055);
            border-radius: 50%;
        }
        .welcome-copy { position: relative; z-index: 1; }
        .welcome h1 {
            margin: 0 0 8px; color: white;
            font-family: 'Manrope', sans-serif; font-size: 28px; line-height: 1.15;
        }
        .welcome p { margin: 0; color: #bfcac6; font-size: 15px; }

        .metric-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 28px; }
        .metric {
            background: white; border: 1px solid #e3e8e6; border-radius: 8px;
            padding: 18px 20px; min-height: 104px;
        }
        .metric-label { color: #73817d; font-size: 13px; font-weight: 600; margin-bottom: 8px; }
        .metric-value { color: #74452d; font-family: 'Manrope', sans-serif; font-size: 28px; font-weight: 800; }
        .metric-detail { color: #8b9894; font-size: 12px; margin-top: 3px; }

        .section-title {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 14px;
        }
        .section-title h2 { margin: 0; color: #74452d; font-family: 'Manrope', sans-serif; font-size: 18px; }

        .tool-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
        .tool-card {
            background: white; border: 1px solid #e3e8e6; border-radius: 8px;
            min-height: 150px; padding: 20px;
            transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
        }
        .tool-card:hover { transform: translateY(-2px); border-color: #d2b39f; box-shadow: 0 8px 24px rgba(116,69,45,.10); }
        .tool-icon {
            width: 38px; height: 38px; border-radius: 7px;
            display: grid; place-items: center; margin-bottom: 14px;
            background: #f1e7df; color: #74452d; font-size: 18px;
        }
        .tool-card h3 { margin: 0 0 6px; color: #74452d; font-size: 15px; }
        .tool-card p { margin: 0; color: #7b8985; font-size: 13px; line-height: 1.45; }

        div[data-testid="stButton"] button {
            width: 100%; border: 1px solid #e8ddd5; background: white; color: #74452d;
            border-radius: 7px; min-height: 150px; padding: 0;
        }
        div[data-testid="stButton"] button:hover {
            border-color: #d2b39f; background: white; color: #74452d;
            box-shadow: 0 8px 24px rgba(24,58,50,.08);
        }
        div[data-testid="stButton"] button:focus:not(:active) {
            border-color: #d2b39f; box-shadow: none; color: #74452d;
        }

        div[data-testid="stButton"] button[kind="primary"] {
            background: #a4653a; border-color: #a4653a; color: white;
        }
        div[data-testid="stButton"] button[kind="primary"]:hover {
            background: #74452d; border-color: #74452d; color: white;
        }

        .welcome-card {
            background: #a4653a;
            border-radius: 8px;
            padding: 34px 38px;
            color: white;
            min-height: 220px;
        }
        .welcome-card h1 { color: white; font-family: 'Manrope', sans-serif; font-size: 30px; margin: 0 0 12px; }
        .welcome-card p { color: #f4ede7; font-size: 16px; line-height: 1.65; max-width: 760px; }
        .home-section { margin-top: 26px; }
        .home-section h2 { color: #74452d; font-family: 'Manrope', sans-serif; font-size: 20px; }
        .value-card {
            background: white; border: 1px solid #e8ddd5; border-radius: 8px;
            padding: 20px; min-height: 150px;
        }
        .value-card h3 { color: #74452d; font-size: 16px; margin: 0 0 8px; }
        .value-card p { color: #7b8985; font-size: 14px; line-height: 1.55; }

        @media (max-width: 800px) {
            .block-container { padding: 24px 18px 40px; }
            .metric-row, .tool-grid { grid-template-columns: 1fr; }
            .welcome { padding: 26px 24px; }
            .welcome h1 { font-size: 23px; }
            .top-actions .profile span { display: none; }
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown(
    """
    <div style="display:flex;align-items:center;gap:10px;margin:0 8px 24px">
        <div class="brand-mark" style="width:38px;height:38px">A</div>
        <div style="font-family:'Manrope',sans-serif;font-weight:800;color:#74452d">Barreto Recruta</div>
    </div>
    """,
    unsafe_allow_html=True,
)

application_names = [
    "Página inicial",
    "Banco de currículos",
    "Gestão de vagas",
    "Triagem inteligente",
    "Triagem de currículos",
    "Teste DISC",
    "Entrevistas",
    "Relatórios",
    "Configurações",
]

application_by_page = {
    "inicio": "Página inicial",
    "banco_curriculos": "Banco de currículos",
    "curriculos": "Triagem de currículos",
    "disc": "Teste DISC",
}
default_application = application_by_page.get(st.session_state.page, "Página inicial")

selected_application = st.sidebar.radio(
    "APLICAÇÕES",
    application_names,
    index=application_names.index(default_application),
    key="sidebar_application",
    on_change=change_page_from_sidebar,
)


if st.session_state.page == "banco_curriculos":
    render_banco_curriculos_page()
    st.stop()

if st.session_state.page == "curriculos":
    render_curriculo_page()
    st.stop()

if st.session_state.page == "disc":
    render_disc_page()
    st.stop()

if st.session_state.page == "placeholder":
    st.markdown("## " + selected_application)
    st.write("Esta aplicação está preparada para receber novos processos da Barreto Recruta.")
    st.info("Use o menu lateral para voltar à página inicial ou acessar a triagem e o teste DISC.")
    st.stop()

st.markdown(
    """
    <div class="welcome-card">
        <h1>Olá, Assíria. Seja bem-vinda!</h1>
        <p>A Barreto Recruta aproxima pessoas e oportunidades com processos claros, humanos e objetivos. Aqui, sua equipe pode organizar candidatos, vagas e avaliações em um espaço único.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown('<div class="metric"><div class="metric-label">Vagas abertas</div><div class="metric-value">12</div><div class="metric-detail">3 iniciadas esta semana</div></div>', unsafe_allow_html=True)
with col2:
    st.markdown('<div class="metric"><div class="metric-label">Candidatos ativos</div><div class="metric-value">248</div><div class="metric-detail">Em processos de seleção</div></div>', unsafe_allow_html=True)
with col3:
    st.markdown('<div class="metric"><div class="metric-label">Entrevistas agendadas</div><div class="metric-value">18</div><div class="metric-detail">Próximos 7 dias</div></div>', unsafe_allow_html=True)

st.markdown(
    '<div class="home-section"><h2>Como podemos ajudar hoje?</h2></div>',
    unsafe_allow_html=True,
)

value1, value2, value3 = st.columns(3)
with value1:
    st.markdown(
        '<div class="value-card"><h3>Conhecer pessoas</h3><p>Organize currículos e encontre profissionais que realmente se aproximem das necessidades de cada vaga.</p></div>',
        unsafe_allow_html=True,
    )
with value2:
    st.markdown(
        '<div class="value-card"><h3>Escolher com propósito</h3><p>Use critérios objetivos e ferramentas de avaliação para conduzir cada etapa com mais clareza.</p></div>',
        unsafe_allow_html=True,
    )
with value3:
    st.markdown(
        '<div class="value-card"><h3>Cuidar da experiência</h3><p>Coloque candidatos e gestores em um processo acolhedor, organizado e transparente.</p></div>',
        unsafe_allow_html=True,
    )
