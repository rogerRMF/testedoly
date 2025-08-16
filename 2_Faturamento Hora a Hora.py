import streamlit as st
import pandas as pd
import pygsheets
import plotly.express as px
import plotly.graph_objects as go

# ----------------------- AUTENTICAÇÃO GOOGLE SHEETS -----------------------
credenciais_path = "cred.json"
gc = pygsheets.authorize(service_file=credenciais_path)
sheet_url = "https://docs.google.com/spreadsheets/d/1mDjfiXdYIXV-FdCkbSNYh2UuPm-ctKv5HLScYIUbjKs/edit#gid=0"

# ----------------------- LEITURA DADOS PÁGINA 4 -----------------------
aba = gc.open_by_url(sheet_url).worksheet_by_title("Página4")
df = pd.DataFrame(aba.get_all_records())

# Cria df completo
df_completo = pd.DataFrame(aba.get_all_records())
df_completo['Data Real'] = pd.to_datetime(df_completo['Data Real'], dayfirst=True)

# ----------------------- SIDEBAR PARA FILTRAR POR DATA REAL -----------------------
df['Data Real'] = pd.to_datetime(df['Data Real'], dayfirst=True)

# Data máxima e a anterior
data_maxima = df['Data Real'].max().date()
data_anterior = (df['Data Real'].sort_values().unique()[-2]).date() if len(df['Data Real'].unique()) > 1 else data_maxima

# Apenas duas opções: anterior e máxima
datas_disponiveis = [data_anterior, data_maxima]

# Selectbox na sidebar (já filtrado na data máxima por padrão)
data_selecionada = st.sidebar.selectbox(
    "Selecione a Data Real:", 
    options=datas_disponiveis, 
    index=1  # <<< deixa a data máxima como padrão
)

# Filtra dataframe
if data_selecionada:
    df = df[df['Data Real'].dt.date == data_selecionada]

# ----------------------- MÉTRICAS -----------------------
st.subheader("Faturamento de Pedidos (ED) Hora a Hora")
total_pedidos = df['Pedido'].nunique()
meta_pedidos = 1902
percentual_meta = (total_pedidos / meta_pedidos) * 100

# CSS para métricas com borda e altura
st.markdown("""
    <style>
    div[data-testid="stMetric"] {
        height: 170px;
        padding: 31px;
        font-size: 32px;
        border: 2px solid #ccc; /* Borda cinza */
        border-radius: 10px;    /* Cantos arredondados */
    }
    div[data-testid="stMetric"] label {
        font-size: 18px;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# Formatação dos números
total_pedidos_str = f"{total_pedidos:,}".replace(",", ".")
meta_pedidos_str = f"{meta_pedidos:,}".replace(",", ".")
percentual_meta_str = f"{percentual_meta:.1f}%"
diff_meta_str = f"{total_pedidos - meta_pedidos:,}".replace(",", ".")

# Layout das métricas
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total de Pedidos", total_pedidos_str, border=True)
col2.metric("Meta de Pedidos", meta_pedidos_str, border=True)
col3.metric("Percentual da Meta", percentual_meta_str, border=True)
col4.metric("Diferença p/ Meta", diff_meta_str, border=True)

# ----------------------- GRÁFICO DE HORA -----------------------
df_agg = df.groupby(['Hora', 'Tipo Venda'])['Pedido'].nunique().reset_index()
df_agg.rename(columns={'Pedido': 'Qtd Pedidos Distintos'}, inplace=True)
df_agg['Hora'] = df_agg['Hora'].astype(str).str.strip().astype(int)
df_agg['Hora_ordem'] = (df_agg['Hora'] - 22) % 24
df_agg = df_agg.sort_values('Hora_ordem')
df_agg['Hora_str'] = df_agg['Hora'].astype(str)
ordem_horas = [str(h) for h in range(22, 24)] + [str(h) for h in range(0, 22)]

fig_hora = px.bar(
    df_agg, x='Hora_str', y='Qtd Pedidos Distintos',
    color='Tipo Venda', text='Qtd Pedidos Distintos',
    labels={'Hora_str': 'Hora do Dia', 'Qtd Pedidos Distintos': 'Pedidos Distintos'},
    color_discrete_map={
        "Venda Faturada": "#006580",
        "Venda Ecommerce": "#E1C233",
        "Reentrega Faturada (Print)": "#AC95DA"
    }
)
fig_hora.update_traces(textposition='inside', textfont=dict(size=14, color='white'), width=0.85)

fig_hora.update_layout(
    barmode='stack',
    xaxis=dict(
        type='category',
        categoryorder='array',
        categoryarray=ordem_horas,
        tickangle=-45,
        tickfont=dict(size=15, color='black')
    ),
    yaxis=dict(title='Pedidos Distintos'),
    margin=dict(l=50, r=50, t=120, b=120),
    legend=dict(orientation="h", yanchor="top", y=1.1, xanchor="left"),
    height=550,
    bargap=0.2
)

totais = df_agg.groupby('Hora_str')['Qtd Pedidos Distintos'].sum().reset_index()
fig_hora.add_trace(go.Scatter(
    x=totais['Hora_str'], y=totais['Qtd Pedidos Distintos'],
    text=totais['Qtd Pedidos Distintos'], mode='text',
    textposition='top center', textfont=dict(size=14, color='black'),
    showlegend=False
))

st.plotly_chart(fig_hora, use_container_width=True)

# ======================= AGRUPAMENTO POR TURNO =======================
df_turno = df.groupby(['Turno', 'Tipo Venda'])['Pedido'].nunique().reset_index()
df_turno.rename(columns={'Pedido': 'Qtd Pedidos Distintos'}, inplace=True)
df_tipo = df.groupby('Tipo Venda')['Pedido'].nunique().reset_index()
df_tipo.rename(columns={'Pedido': 'Qtd Pedidos Distintos'}, inplace=True)
ordem_turnos = ['T3', 'T1', 'T2']

# ----------------------- GRÁFICO DE BARRAS (TURNOS) -----------------------
fig_turno = px.bar(
    df_turno, x='Turno', y='Qtd Pedidos Distintos',
    color='Tipo Venda', text='Qtd Pedidos Distintos',
    labels={'Turno': 'Turno', 'Qtd Pedidos Distintos': 'Pedidos Distintos'},
    color_discrete_map={
        "Venda Faturada": "#006580",
        "Venda Ecommerce": "#E1C233",
        "Reentrega Faturada (Print)": "#AC95DA"
    }
)
fig_turno.update_traces(textposition='inside', textfont=dict(size=14, color='white'), width=0.7)
fig_turno.update_layout(
    xaxis=dict(categoryorder='array', categoryarray=ordem_turnos),
    barmode='stack',
    yaxis=dict(title='Pedidos Distintos'),
    margin=dict(l=50, r=50, t=120, b=120),
    legend=dict(orientation="h", yanchor="top", y=1.25, xanchor="left"),
    height=550,
    bargap=0.2
)
totais_turno = df_turno.groupby('Turno')['Qtd Pedidos Distintos'].sum().reset_index()
fig_turno.add_trace(go.Scatter(
    x=totais_turno['Turno'], y=totais_turno['Qtd Pedidos Distintos'],
    text=totais_turno['Qtd Pedidos Distintos'], mode='text',
    textposition='top center', textfont=dict(size=14, color='black'),
    showlegend=False
))

# ----------------------- GRÁFICO DE ROSCA -----------------------
RAIO_ROSCA = 0.80
TAMANHO_ROTULOS = 20
df_tipo['Qtd_Formatada'] = df_tipo['Qtd Pedidos Distintos'].apply(lambda x: f"{x:,}".replace(",", "."))

fig_tipo = px.pie(
    df_tipo, names='Tipo Venda', values='Qtd Pedidos Distintos',
    hole=RAIO_ROSCA, color='Tipo Venda',
    color_discrete_map={
        "Venda Faturada": "#006580",
        "Venda Ecommerce": "#E1C233",
        "Reentrega Faturada (Print)": "#AC95DA"
    }
)

fig_tipo.update_traces(
    textposition='outside',
    textinfo='text+percent',
    text=df_tipo['Qtd_Formatada'],
    textfont=dict(size=TAMANHO_ROTULOS)
)
fig_tipo.update_layout(
    margin=dict(l=50, r=50, t=120, b=120),
    height=560,
    width=800,
    legend=dict(orientation="v", yanchor="top", y=1.0, xanchor="right", x=1.04)
)

# ----------------------- EXIBIÇÃO FINAL -----------------------
col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(fig_turno, use_container_width=True)
with col2:
    st.plotly_chart(fig_tipo, use_container_width=True)
