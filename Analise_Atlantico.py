# analise_atlantico.py → VERSÃO FINAL 100% FUNCIONAL (24/11/2025)
# Todas as 6 abas + Filtro de Cliente na Aba 4 funcionando perfeitamente

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Atlântico - Dashboard", layout="wide")
st.title("Dashboard Atlântico - Análise Completa de Tarefas")

# ============================= SIDEBAR =============================
with st.sidebar:
    st.header("Upload do arquivo")
    uploaded_file = st.file_uploader("Escolha o CSV ou Excel", type=["csv", "xlsx", "xls"])
    if uploaded_file is None:
        st.info("Aguardando upload do arquivo...")
        st.stop()

    if uploaded_file.name.endswith(('.xlsx', '.xls')):
        df_raw = pd.read_excel(uploaded_file)
    else:
        df_raw = pd.read_csv(uploaded_file, encoding='utf-8', sep=',', on_bad_lines='skip')

    st.success(f"Arquivo carregado → {len(df_raw):,} linhas")

    # Detectar coluna de data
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
    st.success(f"Coluna de data usada: **{data_col}**")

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
responsavel_col = next((c for c in df.columns if any(x in str(c).lower() for x in ['responsável', 'aberta por', 'para'])), None)
if responsavel_col is None and len(df.columns) > 14:
    responsavel_col = df.columns[14]

tarefa_keywords = ['tarefa', 'id', 'número', 'ticket', 'assunto', 'título', 'protocolo']
tarefa_col = next((c for c in df.columns if any(k in str(c).lower() for k in tarefa_keywords)), df.columns[0])

total = len(df)
sim = df[reaberta_col].astype(str).str.strip().str.lower().eq('sim').sum() if reaberta_col else 0
nao = total - sim

# ============================= ABAS =============================
# Atualizando as tabs para incluir as novas abas
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "1 - Tarefas Reabertas",
    "2 - SLA (Desejada × Fechada)",
    "3 - Esforço Estimado × Lançado",
    "4 - Análise por Cliente",
    "5 - Produtividade Individual",
    "6 - Tipos de Tarefa"
])

# ============================= ABA 1 - REABERTAS =============================
with tab1:
    st.header("1 - Análise de Tarefas Reabertas")

    st.markdown("""
    <style>
        .card {padding:20px; border-radius:12px; text-align:center; box-shadow:0 4px 12px rgba(0,0,0,0.15); color:white; height:160px; display:flex; flex-direction:column; justify-content:center;}
        .card-total {background:#3498db;}
        .card-reabertas {background:#e67e22;}
        .card-futuro {background:#95a5a6;}
        .big-number {font-size:2.8rem; font-weight:bold;}
        .label {font-size:1.1rem; opacity:0.9;}
        .valor {font-size:2.3rem; font-weight:bold;}
    </style>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f'<div class="card card-total"><div class="label">Total de Tarefas</div><div class="big-number">{total:,}</div></div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f'''
        <div class="card card-reabertas">
            <div class="label">Reabertas</div>
            <div style="display:flex; justify-content:space-around; height:90px; align-items:center;">
                <div style="text-align:center;"><div class="label">SIM</div><div class="valor">{sim:,}</div></div>
                <div style="text-align:center;"><div class="label">NÃO</div><div class="valor">{nao:,}</div></div>
            </div>
        </div>
        ''', unsafe_allow_html=True)
    with c3:
        st.markdown('<div class="card card-futuro"><div class="label">Em breve mais KPIs</div><div class="big-number">—</div></div>', unsafe_allow_html=True)

    if sim > 0:
        fig_pie = px.pie(values=[sim, nao], names=['Reabertas', 'Não Reabertas'], hole=0.5,
                         color_discrete_sequence=['#e67e22', '#3498db'])
        fig_pie.update_traces(textinfo='percent+label', textposition='inside')
        fig_pie.update_layout(showlegend=False, margin=dict(t=40, b=20))
        st.plotly_chart(fig_pie, use_container_width=True)

    if reaberta_col and sim > 0 and responsavel_col:
        st.markdown("### Quem reabriu as tarefas?")
        df_reab = df[df[reaberta_col].astype(str).str.strip().str.lower() == "sim"].copy()
        df_reab['Responsável'] = df_reab[responsavel_col].astype(str).str.strip()
        df_reab = df_reab[df_reab['Responsável'].str.lower() != 'nan']

        if len(df_reab) > 0:
            df_reab['Cliente'] = df_reab.iloc[:, 1].astype(str).str.strip().replace(['nan', ''], 'Sem cliente')
            df_reab['Nome da Tarefa'] = df_reab.iloc[:, 11].astype(str).str.strip().replace(['nan', ''], 'Sem descrição')
            df_reab['Data'] = pd.to_datetime(df_reab[data_col]).dt.strftime("%d/%m/%Y")

            tabela = df_reab[['Responsável', 'Cliente', 'Nome da Tarefa', tarefa_col, 'Data']].copy()
            tabela.rename(columns={tarefa_col: 'ID'}, inplace=True)
            tabela['ID'] = pd.to_numeric(tabela['ID'], errors='coerce').astype('Int64')
            tabela = tabela.sort_values(['Responsável', 'Data'], ascending=[True, False])

            contagem = tabela['Responsável'].value_counts().reset_index()
            contagem.columns = ['Responsável', 'Quantidade']
            fig_bar = px.bar(contagem, x='Quantidade', y='Responsável', orientation='h',
                             text='Quantidade', color='Quantidade', color_continuous_scale='Oranges')
            fig_bar.update_traces(textposition='outside')
            fig_bar.update_layout(height=max(400, len(contagem)*50), showlegend=False,
                                  yaxis={'categoryorder':'total ascending'})
            st.plotly_chart(fig_bar, use_container_width=True)

            responsáveis = ["Todos"] + sorted(tabela['Responsável'].unique().tolist())
            filtro = st.selectbox("Filtrar por responsável:", responsáveis, index=0, key="filtro_reabertas")
            tabela_filtrada = tabela if filtro == "Todos" else tabela[tabela['Responsável'] == filtro]

            st.dataframe(tabela_filtrada.style.format({'ID': lambda x: f"{int(x)}" if pd.notna(x) else "—"}),
                         use_container_width=True, height=600)

            csv = tabela_filtrada.to_csv(index=False, encoding='utf-8-sig')
            nome = "todos" if filtro == "Todos" else filtro.lower().replace(" ", "_")
            st.download_button("Baixar CSV", data=csv,
                               file_name=f"reabertas_{nome}_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
                               mime="text/csv")

# ============================= ABA 2 - SLA (CORRIGIDA 100%) =============================
# ============================= ABA 2 - SLA (VERSÃO 100% CORRIGIDA E CONFIÁVEL) =============================
with tab2:
    st.header("2 - Análise de SLA: Entrega Desejada × Fechada")

    col_desejada = df.columns[16]  # Q
    col_fechada  = df.columns[18]  # S
    col_equipe   = df.columns[7]   # H

    df_sla = df.copy()
    df_sla[col_desejada] = pd.to_datetime(df_sla[col_desejada], dayfirst=True, errors='coerce')
    df_sla[col_fechada]  = pd.to_datetime(df_sla[col_fechada],  dayfirst=True, errors='coerce')

    # === FILTRO ANTI-DATAS ABSURDAS (ESSA É A MÁGICA!) ===
    # Remove datas antes de 2015 e depois de 2030 + linhas sem data
    df_sla = df_sla.dropna(subset=[col_desejada, col_fechada])
    df_sla = df_sla[
        (df_sla[col_desejada].dt.year >= 2015) &
        (df_sla[col_desejada].dt.year <= 2030) &
        (df_sla[col_fechada].dt.year >= 2015) &
        (df_sla[col_fechada].dt.year <= 2030)
    ]

    if len(df_sla) == 0:
        st.success("Nenhuma tarefa com datas válidas para análise de SLA.")
        st.stop()

    # Cálculo preciso em horas
    df_sla['Horas_Diferenca'] = ((df_sla[col_fechada] - df_sla[col_desejada]).dt.total_seconds() / 3600).round(2)

    # Separar atrasadas e adiantadas
    atrasadas   = df_sla[df_sla['Horas_Diferenca'] > 0]
    adiantadas  = df_sla[df_sla['Horas_Diferenca'] <= 0]

    # Métricas limpas
    total_analisadas = len(df_sla)
    qtd_atrasadas    = len(atrasadas)
    media_atraso     = atrasadas['Horas_Diferenca'].mean().round(1) if qtd_atrasadas > 0 else 0
    media_adiant     = (-adiantadas['Horas_Diferenca']).mean().round(1) if len(adiantadas) > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1: st.metric("Tarefas Analisadas", total_analisadas)
    with c2: st.metric("Com Atraso", qtd_atrasadas, delta=f"{qtd_atrasadas/total_analisadas*100:.1f}%" if total_analisadas>0 else None)
    with c3: st.metric("Média de Atraso", f"{media_atraso}h" if media_atraso > 0 else "—")
    with c4: st.metric("Média de Adiantamento", f"{media_adiant}h" if media_adiant > 0 else "—")

    if qtd_atrasadas == 0:
        st.balloons()
        st.success("PARABÉNS! Todas as tarefas foram entregues no prazo ou antes!")
    else:
        # Por equipe (só atrasadas)
        atrasadas['Equipe'] = atrasadas[col_equipe].astype(str).str.strip()
        atrasadas = atrasadas[atrasadas['Equipe'].str.lower() != 'nan']

        if len(atrasadas) > 0:
            por_equipe = atrasadas.groupby('Equipe')['Horas_Diferenca'].agg(
                Média=('mean'),
                Máximo=('max'),
                Tarefas=('count')
            ).round(1).sort_values('Média', ascending=False).reset_index()

            fig = px.bar(por_equipe,
                         x='Média', y='Equipe', orientation='h',
                         text='Média',
                         color='Média',
                         color_continuous_scale='Reds',
                         title="Média de Atraso por Equipe (horas)")
            fig.update_traces(texttemplate='%{text}h', textposition='outside')
            fig.update_layout(height=max(400, len(por_equipe)*50),
                              yaxis={'categoryorder': 'total ascending'},
                              showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

            # Tabela
            por_equipe_display = por_equipe.copy()
            por_equipe_display.columns = ['Equipe', 'Média Atraso (h)', 'Maior Atraso (h)', 'Tarefas Atrasadas']
            st.dataframe(por_equipe_display.style.format({
                'Média Atraso (h)': '{:.1f}',
                'Maior Atraso (h)': '{:.1f}'
            }), use_container_width=True)

            # Download
            st.download_button(
                "Baixar Atrasos por Equipe",
                por_equipe_display.to_csv(index=False, encoding='utf-8-sig'),
                f"SLA_atrasos_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
                "text/csv"
            )
        else:
            st.info("Nenhuma tarefa atrasada com equipe identificada.")

# ============================= ABA 3 - ESFORÇO =============================
with tab3:
    st.header("3 - Análise de Esforço: Estimado × Lançado")

    if len(df.columns) < 22:
        st.error("Planilha não tem colunas suficientes.")
    else:
        col_estimado = df.columns[19]  # T
        col_lancado  = df.columns[21]  # V

        df_effort = df.copy()
        df_effort[col_estimado] = pd.to_numeric(df_effort[col_estimado], errors='coerce')
        df_effort[col_lancado]  = pd.to_numeric(df_effort[col_lancado],  errors='coerce')
        df_effort = df_effort.dropna(subset=[col_estimado, col_lancado])
        df_effort = df_effort[(df_effort[col_estimado] > 0) | (df_effort[col_lancado] > 0)]

        if len(df_effort) == 0:
            st.warning("Nenhum dado de esforço encontrado.")
        else:
            df_effort['% Realizado'] = (df_effort[col_lancado] / df_effort[col_estimado] * 100).round(1)

            muito_baixo = len(df_effort[df_effort['% Realizado'] < 10])
            baixo       = len(df_effort[(df_effort['% Realizado'] >= 10) & (df_effort['% Realizado'] < 30)])
            aceitavel   = len(df_effort[(df_effort['% Realizado'] >= 30) & (df_effort['% Realizado'] < 80)])
            dentro      = len(df_effort[(df_effort['% Realizado'] >= 80) & (df_effort['% Realizado'] <= 120)])
            acima       = len(df_effort[df_effort['% Realizado'] > 120])

            c1, c2, c3, c4, c5 = st.columns(5)
            c1.metric("Muito Baixo (<10%)",  muito_baixo)
            c2.metric("Baixo (10-30%)",      baixo)
            c3.metric("Aceitável (30-80%)",  aceitavel)
            c4.metric("Dentro (±20%)",       dentro)
            c5.metric("Acima (>120%)",       acima)

            fig = px.scatter(df_effort, x=col_estimado, y=col_lancado,
                             size=df_effort['% Realizado'].abs(), color='% Realizado',
                             hover_data=[tarefa_col], color_continuous_scale='RdYlGn')
            fig.add_scatter(x=[0, df_effort[col_estimado].max()*1.1],
                            y=[0, df_effort[col_estimado].max()*1.1],
                            mode='lines', line=dict(dash='dash', color='gray'), name='Ideal')
            st.plotly_chart(fig, use_container_width=True)

            tabela = df_effort[[tarefa_col, responsavel_col, col_estimado, col_lancado, '% Realizado']].copy()
            tabela.rename(columns={tarefa_col: 'ID', responsavel_col: 'Responsável',
                                   col_estimado: 'Estimado (h)', col_lancado: 'Lançado (h)'}, inplace=True)

            def cor(val):
                if val < 10:   return 'background-color: #8e44ad; color:white'
                if val < 30:   return 'background-color: #e67e22; color:white'
                if val < 80:   return 'background-color: #f1c40f; color:black'
                if val <= 120: return 'background-color: #27ae60; color:white'
                return 'background-color: #c0392b; color:white'

            st.dataframe(tabela.style.format({'Estimado (h)': '{:.1f}', 'Lançado (h)': '{:.1f}', '% Realizado': '{:.1f}%'})
                         .applymap(cor, subset=['% Realizado']), use_container_width=True, height=600)

            st.download_button("Baixar Esforço", tabela.to_csv(index=False, encoding='utf-8-sig'),
                               f"esforco_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv", "text/csv")

# ============================= ABA 4 - ANÁLISE POR CLIENTE =============================
with tab4:
    st.header("4 - Análise por Cliente: Horas Consumidas e Distância entre Datas")

    col_cliente   = df.columns[1]   # Cliente
    col_desejada  = df.columns[16]  # Entrega desejada
    col_fechada   = df.columns[18]  # Fechada em
    col_horas_reg = df.columns[21]  # Já registradas h

    df_analise = df.copy()
    df_analise[col_desejada] = pd.to_datetime(df_analise[col_desejada], dayfirst=True, errors='coerce')
    df_analise[col_fechada]  = pd.to_datetime(df_analise[col_fechada],  dayfirst=True, errors='coerce')
    df_analise['Horas_Registradas'] = pd.to_numeric(df_analise[col_horas_reg], errors='coerce').fillna(0)

    df_analise = df_analise.dropna(subset=[col_desejada, col_fechada]).copy()
    df_analise['Dias_Distancia'] = (df_analise[col_fechada] - df_analise[col_desejada]).dt.days

    if len(df_analise) == 0:
        st.warning("Nenhum registro com datas válidas.")
    else:
        per_client = df_analise.groupby(col_cliente).agg(
            Total_Tarefas=('Horas_Registradas', 'count'),
            Total_Horas=('Horas_Registradas', 'sum'),
            Tarefas_Com_Horas=('Horas_Registradas', lambda x: (x > 0).sum()),
            Media_Horas=('Horas_Registradas', lambda x: x[x > 0].mean() if (x > 0).any() else 0),
            Media_Distancia_Dias=('Dias_Distancia', 'mean')
        ).round(2).reset_index()
        per_client = per_client.sort_values('Total_Horas', ascending=False)

        st.subheader("Filtro de Cliente")
        clientes = ["Todos os Clientes"] + sorted(per_client[col_cliente].unique().tolist())
        cliente_sel = st.selectbox("Selecione o cliente:", clientes, index=0)

        df_view = per_client if cliente_sel == "Todos os Clientes" else per_client[per_client[col_cliente] == cliente_sel]
        sufixo = "" if cliente_sel == "Todos os Clientes" else f" → {cliente_sel}"

        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Total Tarefas", f"{df_view['Total_Tarefas'].sum():,}")
        with c2: st.metric("Total Horas", f"{df_view['Total_Horas'].sum():.1f} h")
        with c3: st.metric("Média Horas/Tarefa (exclui 0)", f"{df_view['Media_Horas'].mean():.2f} h")
        with c4: st.metric("Média Distância (dias)", f"{df_view['Media_Distancia_Dias'].mean():.1f}")

        fig_h = px.bar(df_view, x='Total_Horas', y=col_cliente, orientation='h',
                       text='Total_Horas', color='Total_Horas', color_continuous_scale='Blues',
                       title=f"Ranking de Horas Consumidas{sufixo}")
        fig_h.update_traces(textposition='outside')
        fig_h.update_layout(height=max(400, len(df_view)*35), showlegend=False, yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_h, use_container_width=True)

        fig_d = px.bar(df_view, x='Media_Distancia_Dias', y=col_cliente, orientation='h',
                       text='Media_Distancia_Dias', color='Media_Distancia_Dias', color_continuous_scale='Oranges',
                       title=f"Média Distância Desejada × Fechada (dias){sufixo}")
        fig_d.update_traces(textposition='outside')
        fig_d.update_layout(height=max(400, len(df_view)*35), showlegend=False, yaxis={'categoryorder':'total ascending'})
        st.plotly_chart(fig_d, use_container_width=True)

        tabela = df_view[[col_cliente, 'Total_Tarefas', 'Total_Horas', 'Tarefas_Com_Horas', 'Media_Horas', 'Media_Distancia_Dias']].copy()
        tabela.columns = ['Cliente', 'Total Tarefas', 'Total Horas', 'Tarefas >0h', 'Média Horas (exclui 0)', 'Média Distância (dias)']
        st.subheader(f"Detalhamento{sufixo}")
        st.dataframe(tabela.style.format({'Total Horas': '{:.2f}', 'Média Horas (exclui 0)': '{:.2f}', 'Média Distância (dias)': '{:.1f}'}),
                     use_container_width=True, height=600)

        nome_arq = "todos" if cliente_sel == "Todos os Clientes" else cliente_sel.lower().replace(" ", "_").replace("/", "_")
        st.download_button("Baixar CSV", tabela.to_csv(index=False, encoding='utf-8-sig'),
                           f"cliente_{nome_arq}_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv", "text/csv")

# ============================= ABA 5 - PRODUTIVIDADE INDIVIDUAL =============================
with tab5:
    st.header("5 - Produtividade Individual dos Colaboradores")

    # Colunas já detectadas anteriormente
    col_responsavel = responsavel_col
    col_horas_reg   = df.columns[21]  # V
    col_estimado    = df.columns[19]  # T
    col_fechada     = df.columns[18]  # S

    df_prod = df.copy()
    df_prod['Horas_Lançadas'] = pd.to_numeric(df_prod[col_horas_reg], errors='coerce').fillna(0)
    df_prod['Horas_Estimadas'] = pd.to_numeric(df_prod[col_estimado], errors='coerce').fillna(0)
    df_prod['Responsável'] = df_prod[col_responsavel].astype(str).str.strip()

    # Filtrar apenas quem lançou horas
    df_prod = df_prod[(df_prod['Horas_Lançadas'] > 0) & (df_prod['Responsável'].str.lower() != 'nan')]

    if len(df_prod) == 0:
        st.warning("Nenhuma hora lançada encontrada para análise de produtividade.")
    else:
        prod = df_prod.groupby('Responsável').agg(
            Tarefas_Concluídas=('Horas_Lançadas', 'count'),
            Total_Horas=('Horas_Lançadas', 'sum'),
            Horas_Estimadas=('Horas_Estimadas', 'sum'),
            Média_Horas_por_Tarefa=('Horas_Lançadas', 'mean')
        ).round(2)

        # Desvio de estimativa (negativo = superestimou → bom | positivo = subestimou → ruim)
        prod['Desvio_%'] = ((prod['Total_Horas'] / prod['Horas_Estimadas'].replace(0, 0.001)) * 100 - 100).round(1)
        prod = prod.sort_values('Total_Horas', ascending=False).reset_index()

        # Métricas principais
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Colaboradores com Horas", len(prod))
        with c2: st.metric("Total de Horas Lançadas", f"{prod['Total_Horas'].sum():.0f} h")
        with c3: st.metric("Top 1 do Período", prod.iloc[0]['Responsável'] if len(prod)>0 else "-")
        with c4: st.metric("Horas do Líder", f"{prod.iloc[0]['Total_Horas']:.0f} h" if len(prod)>0 else "0")

        # Gráfico Ranking
        fig_rank = px.bar(prod.head(20), x='Total_Horas', y='Responsável', orientation='h',
                          text='Total_Horas', color='Total_Horas', color_continuous_scale='Viridis',
                          title="Ranking de Horas Lançadas – Top 20 Colaboradores")
        fig_rank.update_traces(textposition='outside')
        fig_rank.update_layout(height=max(500, len(prod.head(20))*30), yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_rank, use_container_width=True)

        # Gráfico de precisão
        fig_prec = px.scatter(prod, x='Responsável', y='Desvio_%', size='Total_Horas',
                              color='Desvio_%', color_continuous_scale='RdYlGn',
                              title="Desvio de Estimativa (%) × Volume de Horas")
        fig_prec.add_hline(y=0, line_dash="dash", line_color="gray")
        fig_prec.add_hline(y=20, line_dash="dot", line_color="orange")
        fig_prec.add_hline(y=-20, line_dash="dot", line_color="green")
        st.plotly_chart(fig_prec, use_container_width=True)

        # Tabela detalhada
        tabela_prod = prod[['Responsável', 'Tarefas_Concluídas', 'Total_Horas', 'Média_Horas_por_Tarefa', 'Desvio_%']].copy()
        tabela_prod.columns = ['Colaborador', 'Tarefas', 'Total Horas', 'Média por Tarefa', 'Desvio Estimativa (%)']

        def cor_desvio(val):
            if pd.isna(val): return ''
            if val <= -30: return 'background-color: #27ae60; color:white'   # superestimou muito → ótimo
            if val <= -10: return 'background-color: #95d584; color:black'
            if val <= 20:  return 'background-color: #f1c40f; color:black'
            if val <= 50:  return 'background-color: #e67e22; color:white'
            return 'background-color: #c0392b; color:white'                  # subestimou muito → ruim

        st.subheader("Ranking Completo de Produtividade")
        st.dataframe(tabela_prod.style.format({
            'Total Horas': '{:.1f}',
            'Média por Tarefa': '{:.2f}',
            'Desvio Estimativa (%)': '{:.1f}%'
        }).applymap(cor_desvio, subset=['Desvio Estimativa (%)']),
        use_container_width=True, height=600)

        st.download_button(
            "Baixar Ranking de Produtividade",
            data=tabela_prod.to_csv(index=False, encoding='utf-8-sig'),
            file_name=f"produtividade_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
            mime="text/csv"
        )

# ============================= ABA 6 - TIPOS DE TAREFA =============================
with tab6:
    st.header("6 - Tipos de Tarefa que Mais Consomem Tempo")

    col_tipo_tarefa = df.columns[6]  # Coluna G - Tipo de tarefa
    col_horas_reg   = df.columns[21] # V

    df_tipo = df.copy()
    df_tipo['Horas'] = pd.to_numeric(df_tipo[col_horas_reg], errors='coerce').fillna(0)
    df_tipo['Tipo'] = df_tipo[col_tipo_tarefa].astype(str).str.strip()
    df_tipo = df_tipo[df_tipo['Horas'] > 0]
    df_tipo = df_tipo[~df_tipo['Tipo'].isin(['nan', '', 'None'])]

    if len(df_tipo) == 0:
        st.warning("Nenhuma hora lançada para análise por tipo de tarefa.")
    else:
        ranking_tipo = df_tipo.groupby('Tipo').agg(
            Tarefas=('Horas', 'count'),
            Total_Horas=('Horas', 'sum'),
            Média_Horas=('Horas', 'mean')
        ).round(2).sort_values('Total_Horas', ascending=False).reset_index()

        c1, c2, c3 = st.columns(3)
        with c1: st.metric("Tipos de Tarefa Ativos", len(ranking_tipo))
        with c2: st.metric("Total de Horas", f"{ranking_tipo['Total_Horas'].sum():.0f} h")
        with c3: st.metric("Maior Consumidor", ranking_tipo.iloc[0]['Tipo'])

        # Gráfico Top 15
        fig_bar = px.bar(ranking_tipo.head(15), x='Total_Horas', y='Tipo', orientation='h',
                         text='Total_Horas', color='Total_Horas', color_continuous_scale='Purples',
                         title="Top 15 Tipos de Tarefa que Mais Consomem Horas")
        fig_bar.update_traces(textposition='outside')
        fig_bar.update_layout(height=600, yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_bar, use_container_width=True)

        # Treemap bonito
        fig_tree = px.treemap(ranking_tipo.head(40), path=['Tipo'], values='Total_Horas',
                              color='Total_Horas', color_continuous_scale='Purples',
                              title="Distribuição de Horas por Tipo de Tarefa")
        st.plotly_chart(fig_tree, use_container_width=True)

        # Tabela completa
        tabela_tipo = ranking_tipo[['Tipo', 'Tarefas', 'Total_Horas', 'Média_Horas']].copy()
        tabela_tipo.columns = ['Tipo de Tarefa', 'Qtd. Tarefas', 'Total Horas', 'Média por Tarefa']

        st.subheader("Ranking Completo por Tipo de Tarefa")
        st.dataframe(tabela_tipo.style.format({
            'Total Horas': '{:.1f}',
            'Média por Tarefa': '{:.2f}'
        }), use_container_width=True, height=600)

        st.download_button(
            "Baixar Análise por Tipo de Tarefa",
            data=tabela_tipo.to_csv(index=False, encoding='utf-8-sig'),
            file_name=f"tipos_tarefa_{inicio.strftime('%d%m%Y')}_ate_{fim.strftime('%d%m%Y')}.csv",
            mime="text/csv"
        )

# ============================= RODAPÉ =============================
st.markdown("---")
st.caption(f"Período: {inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')} • {len(df):,} tarefas • Dashboard Atlântico Digital")
