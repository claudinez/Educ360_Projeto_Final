# analise_atlantico.py → VERSÃO FINAL PERFEITA (Card do meio ajustado)

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Dasboard - Atlântico", layout="wide")
st.title("Análise de Tarefas")

# =============================
# UPLOAD + LEITURA
# =============================
with st.sidebar:
    st.header("Upload do arquivo")
    uploaded_file = st.file_uploader("Escolha o CSV ou Excel", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        st.info("Aguardando o upload do arquivo...")
        st.stop()

try:
    if uploaded_file.name.endswith(('.xlsx', '.xls')):
        df_raw = pd.read_excel(uploaded_file)
    else:
        df_raw = pd.read_csv(uploaded_file, encoding='utf-8', sep=',', on_bad_lines='skip')
    st.success(f"Arquivo **{uploaded_file.name}** carregado → {len(df_raw):,} linhas")
except Exception as e:
    st.error(f"Erro ao ler o arquivo: {e}")
    st.stop()

# =============================
# DETECTAR COLUNA DE DATA
# =============================
datetime_cols = df_raw.select_dtypes(include=['datetime64[ns]', 'datetimetz']).columns.tolist()
if not datetime_cols:
    for col in df_raw.columns:
        if any(palavra in str(col).lower() for palavra in ['data', 'date', 'criada', 'aberta', 'fechada']):
            temp = pd.to_datetime(df_raw[col], dayfirst=True, errors='coerce')
            if temp.notna().sum() > 50:
                df_raw[col] = temp
                datetime_cols.append(col)
                break

if not datetime_cols:
    st.error("Nenhuma coluna de data encontrada.")
    st.stop()

data_col = datetime_cols[0]
st.sidebar.success(f"Coluna de data: **{data_col}**")

datas_validas = df_raw[data_col].dropna()
min_date = datas_validas.min().date()
max_date = datas_validas.max().date()

c1, c2 = st.sidebar.columns(2)
inicio = c1.date_input("De", value=min_date, min_value=min_date, max_value=max_date, format="DD/MM/YYYY")
fim    = c2.date_input("Até", value=max_date, min_value=min_date, max_value=max_date, format="DD/MM/YYYY")

df = df_raw[
    (pd.to_datetime(df_raw[data_col], errors='coerce').dt.date >= inicio) &
    (pd.to_datetime(df_raw[data_col], errors='coerce').dt.date <= fim)
].copy().reset_index(drop=True)

st.sidebar.info(f"**{len(df):,} registros** no período")

# =============================
# DETECÇÃO DAS COLUNAS
# =============================
reaberta_col = next((c for c in df.columns if 'reabert' in str(c).lower()), None)
responsavel_col = next((c for c in df.columns if any(x in str(c).lower() for x in ['aberta por', '(o)', 'responsável'])), None)
if responsavel_col is None and len(df.columns) > 14:
    responsavel_col = df.columns[14]

tarefa_keywords = ['tarefa', 'id', 'número', 'ticket', 'assunto', 'título', 'protocolo']
tarefa_col = next((c for c in df.columns if any(k in str(c).lower() for k in tarefa_keywords)), df.columns[0])

total = len(df)
sim = df[reaberta_col].astype(str).str.strip().str.lower().eq('sim').sum() if reaberta_col else 0
nao = total - sim

# =============================
# CARDS PERFEITOS (mesmo tamanho + SIM/NÃO na mesma linha e menor)
# =============================
card_style = """
<div style="
    background:{bg};
    color:white;
    padding:20px;
    border-radius:12px;
    text-align:center;
    height:150px;
    display:flex;
    flex-direction:column;
    justify-content:center;
    box-shadow: 0 4px 12px rgba(0,0,0,0.15);
    font-family: 'Segoe UI', sans-serif;
">
    <h4 style="margin:0 0 12px 0; opacity:0.9; font-size:1.05em; font-weight:600;">{title}</h4>
    <div style="font-size:1.8em; font-weight:bold; letter-spacing:0.5px;">{value}</div>
</div>
"""

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(card_style.format(bg="#3498db", title="Total de Tarefas", value=f"{total:,}"), unsafe_allow_html=True)

with col2:
    st.markdown(card_style.format(
        bg="#e67e22",
        title="Reabertas",
        value=f"""
<div style='display:flex; justify-content:space-around; align-items:center; width:100%;'>
    <div style='display:flex; flex-direction:column; align-items:center; line-height:1.2;'>
        <span style='font-size:0.6em; opacity:0.8;'>SIM</span>
        <span style='font-size:1.0em; font-weight:bold;'>{sim:,}</span>
    </div>
    <div style='display:flex; flex-direction:column; align-items:center; line-height:1.2;'>
        <span style='font-size:0.6em; opacity:0.8;'>NÃO</span>
        <span style='font-size:1.0em; font-weight:bold;'>{nao:,}</span>
    </div>
</div>
"""
    ), unsafe_allow_html=True)

with col3:
    st.markdown(card_style.format(
        bg="#95a5a6",
        title="Em breve mais KPIs",
        value="—"
    ), unsafe_allow_html=True)

# =============================
# GRÁFICO DE PIZZA
# =============================
if sim > 0:
    fig_pie = px.pie(values=[sim, nao], names=['Reabertas', 'Não Reabertas'], hole=0.5,
                     color_discrete_sequence=['#e67e22', '#3498db'])
    fig_pie.update_traces(textinfo='percent+label', textposition='inside')
    fig_pie.update_layout(showlegend=False, margin=dict(t=30, b=30))
    st.plotly_chart(fig_pie, use_container_width=True)

# =============================
# DETALHAMENTO: GRÁFICO → FILTRO → TABELA
# =============================
st.markdown("### Quem reabriu as tarefas?")

if not reaberta_col:
    st.info("Coluna 'Reaberta' não encontrada.")
elif sim == 0:
    st.warning("Nenhuma tarefa reaberta no período selecionado.")
elif not responsavel_col:
    st.info("Coluna do responsável não detectada.")
else:
    df_reab = df[df[reaberta_col].astype(str).str.strip().str.lower() == "sim"].copy()
    df_reab['Responsável'] = df_reab[responsavel_col].astype(str).str.strip()
    df_reab = df_reab[df_reab['Responsável'].str.lower() != 'nan']

    if len(df_reab) == 0:
        st.warning("Nenhum responsável identificado nas tarefas reabertas.")
    else:
        df_reab['Cliente'] = df_reab.iloc[:, 1].astype(str).str.strip().replace(['nan', ''], 'Sem cliente')
        df_reab['Nome da Tarefa'] = df_reab.iloc[:, 11].astype(str).str.strip().replace(['nan', ''], 'Sem descrição')
        df_reab['Data da Tarefa'] = pd.to_datetime(df_reab[data_col]).dt.strftime("%d/%m/%Y")

        tabela = df_reab[['Responsável', 'Cliente', 'Nome da Tarefa', tarefa_col, 'Data da Tarefa']].copy()
        tabela.rename(columns={tarefa_col: 'ID / Protocolo'}, inplace=True)
        tabela['ID / Protocolo'] = pd.to_numeric(tabela['ID / Protocolo'], errors='coerce').astype('Int64')
        tabela = tabela.sort_values(['Responsável', 'Data da Tarefa'], ascending=[True, False]).reset_index(drop=True)

        # Gráfico de barras
        contagem = tabela['Responsável'].value_counts().reset_index()
        contagem.columns = ['Responsável', 'Quantidade']

        fig_bar = px.bar(contagem, x='Quantidade', y='Responsável', orientation='h',
                         text='Quantidade', color='Quantidade', color_continuous_scale='Oranges')
        fig_bar.update_traces(textposition='outside')
        fig_bar.update_layout(height=max(400, len(contagem)*50), showlegend=False,
                              yaxis={'categoryorder': 'total ascending'},
                              title="Tarefas reabertas por responsável")
        st.plotly_chart(fig_bar, use_container_width=True)

        # Filtro abaixo do gráfico
        st.markdown("#### Filtrar por responsável")
        responsáveis = ["Todos"] + sorted(tabela['Responsável'].unique().tolist())
        filtro = st.selectbox("Selecione o responsável:", responsáveis, index=0)

        # Tabela filtrada
        tabela_filtrada = tabela if filtro == "Todos" else tabela[tabela['Responsável'] == filtro]
        info_text = f"Todas as tarefas reabertas → **{len(tabela_filtrada)}** registros" if filtro == "Todos" else f"Tarefas reabertas por **{filtro}** → **{len(tabela_filtrada)}** registro(s)"
        st.info(info_text)

        st.dataframe(
            tabela_filtrada.style
            .format({'ID / Protocolo': lambda x: f"{int(x)}" if pd.notna(x) else "—"})
            .set_properties(**{'text-align': 'left'}),
            use_container_width=True,
            height=600
        )

        # Download
        csv = tabela_filtrada.to_csv(index=False, encoding='utf-8-sig')
        nome_filtro = "todos" if filtro == "Todos" else filtro.lower().replace(" ", "_").replace("/", "_")
        st.download_button(
            label="Baixar tabela exibida como CSV",
            data=csv,
            file_name=f"tarefas_reabertas_{nome_filtro}_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
            mime="text/csv",
            use_container_width=True
        )

# =============================
# RODAPÉ
# =============================
st.markdown("---")
st.caption(f"Período: {inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')} • {len(df):,} registros • Coluna de data: {data_col}")
