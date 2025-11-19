# analise_atlantico.py → VERSÃO FINAL 100% FUNCIONAL (sem erros)

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Atlântico - Dashboard", layout="wide")
st.title("Dashboard Atlântico - Análise de Tarefas")

# ============================= SIDEBAR =============================
with st.sidebar:
    st.header("Upload do arquivo")
    uploaded_file = st.file_uploader("Escolha o CSV ou Excel", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        st.info("Aguardando upload do arquivo...")
        st.stop()

    # Leitura do arquivo
    if uploaded_file.name.endswith(('.xlsx', '.xls')):
        df_raw = pd.read_excel(uploaded_file)
    else:
        df_raw = pd.read_csv(uploaded_file, encoding='utf-8', sep=',', on_bad_lines='skip')
    st.success(f"Arquivo carregado → {len(df_raw):,} linhas")

    # Detectar coluna de data automaticamente
    datetime_cols = df_raw.select_dtypes(include=['datetime64[ns]']).columns.tolist()
    if not datetime_cols:
        for col in df_raw.columns:
            if any(x in str(col).lower() for x in ['data', 'date', 'criada', 'aberta', 'fechada']):
                temp = pd.to_datetime(df_raw[col], dayfirst=True, errors='coerce')
                if temp.notna().sum() > 50:
                    df_raw[col] = temp
                    datetime_cols = [col]
                    break
    if not datetime_cols:
        st.error("Nenhuma coluna de data encontrada.")
        st.stop()

    data_col = datetime_cols[0]
    st.success(f"Coluna de data detectada: **{data_col}**")

    min_date = df_raw[data_col].dropna().min().date()
    max_date = df_raw[data_col].dropna().max().date()

    col1, col2 = st.columns(2)
    inicio = col1.date_input("De", value=min_date, min_value=min_date, max_value=max_date, format="DD/MM/YYYY")
    fim    = col2.date_input("Até", value=max_date, min_value=min_date, max_value=max_date, format="DD/MM/YYYY")

    df = df_raw[
        (pd.to_datetime(df_raw[data_col], errors='coerce').dt.date >= inicio) &
        (pd.to_datetime(df_raw[data_col], errors='coerce').dt.date <= fim)
    ].copy().reset_index(drop=True)

    st.info(f"**{len(df):,} registros** no período selecionado")

# ============================= DETECÇÃO DE COLUNAS =============================
reaberta_col = next((c for c in df.columns if 'reabert' in str(c).lower()), None)
responsavel_col = next((c for c in df.columns if any(x in str(c).lower() for x in ['aberta por', '(o)'])), None)
if responsavel_col is None and len(df.columns) > 14:
    responsavel_col = df.columns[14]

tarefa_keywords = ['tarefa', 'id', 'número', 'ticket', 'assunto', 'título', 'protocolo']
tarefa_col = next((c for c in df.columns if any(k in str(c).lower() for k in tarefa_keywords)), df.columns[0])

total = len(df)
sim = df[reaberta_col].astype(str).str.strip().str.lower().eq('sim').sum() if reaberta_col else 0
nao = total - sim

# ============================= ABAS =============================
tab1, tab2 = st.tabs(["1 - Tarefas Reabertas", "2 - SLA (Desejada × Fechada)"])

# ============================= ABA 1 - REABERTAS =============================
with tab1:
    st.header("1 - Análise de Tarefas Reabertas")

    # =========================== CARDS ===========================
    st.markdown("""
    <style>
        .card {padding:20px; border-radius:12px; text-align:center; box-shadow:0 4px 12px rgba(0,0,0,0.15); color:white; height:160px; display:flex; flex-direction:column; justify-content:center;}
        .card-total {background:#3498db;}
        .card-reabertas {background:#e67e22;}
        .card-futuro {background:#95a5a6;}
        .big-number {font-size:2.8rem; font-weight:bold; margin:8px 0;}
        .label {font-size:1.1rem; opacity:0.9; margin-bottom:4px;}
        .valor {font-size:2.3rem; font-weight:bold;}
    </style>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown(f"""
        <div class="card card-total">
            <div class="label">Total de Tarefas</div>
            <div class="big-number">{total:,}</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="card card-reabertas">
            <div class="label">Reabertas</div>
            <div style="display:flex; justify-content:space-around; align-items:center; height:90px;">
                <div style="text-align:center;">
                    <div class="label">SIM</div>
                    <div class="valor">{sim:,}</div>
                </div>
                <div style="text-align:center;">
                    <div class="label">NÃO</div>
                    <div class="valor">{nao:,}</div>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="card card-futuro">
            <div class="label">Em breve mais KPIs</div>
            <div class="big-number">—</div>
        </div>
        """, unsafe_allow_html=True)

    # =========================== GRÁFICO PIZZA ===========================
    if sim > 0:
        fig_pie = px.pie(values=[sim, nao], names=['Reabertas', 'Não Reabertas'], hole=0.5,
                         color_discrete_sequence=['#e67e22', '#3498db'],
                         title="Proporção de Tarefas Reabertas")
        fig_pie.update_traces(textinfo='percent+label', textposition='inside')
        fig_pie.update_layout(showlegend=False, margin=dict(t=40, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    # ========================= Quem reabriu =========================
    st.markdown("### Quem reabriu as tarefas?")
    if reaberta_col and sim > 0 and responsavel_col:
        df_reab = df[df[reaberta_col].astype(str).str.strip().str.lower() == "sim"].copy()
        df_reab['Responsável'] = df_reab[responsavel_col].astype(str).str.strip()
        df_reab = df_reab[df_reab['Responsável'].str.lower() != 'nan']

        if len(df_reab) > 0:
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
                             text='Quantidade', color='Quantidade', color_continuous_scale='Oranges',
                             title="Quantidade de Reaberturas por Responsável")
            fig_bar.update_traces(textposition='outside')
            fig_bar.update_layout(height=max(400, len(contagem)*50), showlegend=False,
                                  yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig_bar, use_container_width=True)

            # Filtro por responsável
            st.markdown("#### Filtrar por responsável")
            responsáveis = ["Todos"] + sorted(tabela['Responsável'].unique().tolist())
            filtro = st.selectbox("Selecione o responsável:", responsáveis, index=0, key="filtro_reab")

            tabela_filtrada = tabela if filtro == "Todos" else tabela[tabela['Responsável'] == filtro]
            st.info(f"Exibindo {len(tabela_filtrada):,} registro(s)")

            st.dataframe(tabela_filtrada.style.format({'ID / Protocolo': lambda x: f"{int(x)}" if pd.notna(x) else "—"}),
                         use_container_width=True, height=600)

            # Download CSV (linha corrigida)
            csv = tabela_filtrada.to_csv(index=False, encoding='utf-8-sig')
            nome_arq = "todos" if filtro == "Todos" else filtro.lower().replace(" ", "_")
            st.download_button(
                "Baixar CSV das Reaberturas",
                data=csv,
                file_name=f"reabertas_{nome_arq}_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
                mime="text/csv"
            )

# ============================= ABA 2 - SLA =============================
with tab2:
    st.header("2 - Análise de SLA: Entrega Desejada × Fechada")

    col_desejada = df.columns[18]   # Coluna S
    col_fechada  = df.columns[16]   # Coluna Q
    equipe_col   = df.columns[7]    # Coluna H

    df_sla = df.copy()
    df_sla[col_desejada] = pd.to_datetime(df_sla[col_desejada], dayfirst=True, errors='coerce')
    df_sla[col_fechada]  = pd.to_datetime(df_sla[col_fechada],  dayfirst=True, errors='coerce')

    df_sla = df_sla.dropna(subset=[col_desejada, col_fechada])
    if len(df_sla) == 0:
        st.success("Nenhuma tarefa com data desejada e data de fechamento preenchidas.")
        st.stop()

    df_sla['Horas_SLA'] = (df_sla[col_fechada] - df_sla[col_desejada]).dt.total_seconds() / 86400 * 24
    df_sla = df_sla[df_sla['Horas_SLA'] >= 0].copy()   # apenas atrasos

    if len(df_sla) == 0:
        st.success("Parabéns! Todas as tarefas foram entregues dentro do prazo!")
        st.stop()

    df_sla['Equipe'] = df_sla[equipe_col].astype(str).str.strip()
    df_sla = df_sla[df_sla['Equipe'].str.lower() != 'nan']

    sla_por_equipe = (
        df_sla.groupby('Equipe')['Horas_SLA']
        .agg(['mean', 'count'])
        .round(1)
        .sort_values('mean')
        .reset_index()
    )
    sla_por_equipe.columns = ['Equipe', 'Média de Horas', 'Qtd. Tarefas']
    media_geral = df_sla['Horas_SLA'].mean().round(1)

    # Métricas
    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Tarefas com Atraso", len(df_sla))
    with c2: st.metric("Média Geral de Atraso", f"{media_geral} h")
    with c3: st.metric("Equipes com Atraso", len(sla_por_equipe))
    with c4: st.metric("Maior Atraso Médio", f"{sla_por_equipe['Média de Horas'].max()} h")

    # Gráfico
    fig = px.bar(sla_por_equipe, x='Média de Horas', y='Equipe', orientation='h',
                 text='Média de Horas', color='Média de Horas', color_continuous_scale='Reds',
                 title="Tempo Médio de Atraso por Equipe (em horas)")
    fig.update_traces(textposition='outside')
    fig.update_layout(height=max(500, len(sla_por_equipe)*55), showlegend=False,
                      yaxis={'categoryorder': 'total ascending'})
    st.plotly_chart(fig, use_container_width=True)

    # Tabela detalhada + download
    st.subheader("Detalhamento por Equipe")
    st.dataframe(sla_por_equipe.style.format({"Média de Horas": "{:.1f}"}), use_container_width=True)

    csv_sla = sla_por_equipe.to_csv(index=False, encoding='utf-8-sig')
    st.download_button(
        "Baixar Relatório SLA por Equipe",
        data=csv_sla,
        file_name=f"SLA_atraso_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
        mime="text/csv"
    )

# ============================= RODAPÉ =============================
st.markdown("---")
st.caption(f"Período analisado: {inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')} • Total de registros: {len(df):,}")
