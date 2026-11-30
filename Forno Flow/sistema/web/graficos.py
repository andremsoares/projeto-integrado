import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


CORES_STATUS_PADRAO = {
    # Pedidos / Delivery
    "Concluído": "#10B981",
    "Concluída": "#10B981",
    "Concluídas": "#10B981",
    "Entregas": "#10B981",
    "Retiradas": "#3B82F6",
    "Em Preparo": "#3B82F6",
    "Aprovado": "#F59E0B",
    "Saiu para Entrega": "#8B5CF6",
    "Cancelado": "#EF4444",
    "Cancelada": "#EF4444",
    "Cancelados": "#EF4444",
    "Canceladas": "#EF4444",
    # Estoque
    "Estoque ideal": "#10B981",
    "Estoque médio": "#3B82F6",
    "Estoque baixo": "#F59E0B",
    "Estoque crítico": "#F97316",
    "Fora de estoque": "#EF4444",
    "Desativado": "#64748B",
    "Normais": "#10B981",
    "Críticos": "#EF4444",
}

PALETA_PADRAO = ["#6366F1", "#10B981", "#F59E0B", "#3B82F6", "#EF4444", "#8B5CF6", "#EC4899"]


def _converter_datas(serie):
    try:
        return pd.to_datetime(serie, format="mixed", dayfirst=True, errors="coerce")
    except (TypeError, ValueError):
        return pd.to_datetime(serie, dayfirst=True, errors="coerce")


def agrupar_evolucao_diaria(registros, col_data="data_hora", col_valor=None):
    """Agrupa registros por dia (ordenado cronologicamente) somando valores ou contando ocorrências."""
    if not registros:
        return pd.DataFrame(columns=["Data", "Valor"])

    df = pd.DataFrame([dict(r) for r in registros])
    if col_data not in df.columns:
        return pd.DataFrame(columns=["Data", "Valor"])

    df["_dt"] = _converter_datas(df[col_data])
    df = df.dropna(subset=["_dt"])
    if df.empty:
        return pd.DataFrame(columns=["Data", "Valor"])

    df["_dia"] = df["_dt"].dt.date

    if col_valor and col_valor in df.columns:
        df[col_valor] = pd.to_numeric(df[col_valor], errors="coerce").fillna(0.0)
        agrupado = df.groupby("_dia", as_index=False)[col_valor].sum().rename(columns={col_valor: "Valor"})
    else:
        agrupado = df.groupby("_dia", as_index=False).size().rename(columns={"size": "Valor"})

    agrupado = agrupado.sort_values("_dia")
    agrupado["Data"] = pd.to_datetime(agrupado["_dia"]).dt.strftime("%d/%m")
    return agrupado[["Data", "Valor"]]


def grafico_pizza_status(
    df,
    col_nome,
    col_valor,
    mapa_cores=None,
    sufixo_valor="",
    prefixo_valor="",
    altura=340,
):
    """Gráfico de pizza exibindo porcentagens nas fatias."""
    cores = {**CORES_STATUS_PADRAO, **(mapa_cores or {})}

    fig = px.pie(
        df,
        names=col_nome,
        values=col_valor,
        color=col_nome,
        color_discrete_map=cores,
        color_discrete_sequence=PALETA_PADRAO,
    )
    fig.update_traces(
        textposition="inside",
        textinfo="percent",
        insidetextorientation="horizontal",
        textfont_size=14,
        marker=dict(line=dict(color="rgba(255,255,255,0.6)", width=1.5)),
        hovertemplate=(
            "<b>%{label}</b><br>"
            f"Valor: {prefixo_valor}%{{value:,.2f}}{sufixo_valor}<br>"
            "Participação: %{percent}<extra></extra>"
            if prefixo_valor == "R$ "
            else "<b>%{label}</b><br>Quantidade: %{value}<br>Participação: %{percent}<extra></extra>"
        ),
    )
    fig.update_layout(
        height=altura,
        margin=dict(t=10, b=45, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.06,
            xanchor="center",
            x=0.5,
            title_text="",
        ),
    )
    return fig


def grafico_barras(
    df,
    col_x,
    col_y,
    cores=None,
    prefixo_y="",
    titulo_y=None,
    altura=350,
    agrupado=False,
):
    """Gráfico de barras (simples ou agrupado) com visual limpo."""
    if isinstance(col_y, list):
        fig = px.bar(
            df,
            x=col_x,
            y=col_y,
            barmode="group" if agrupado else "relative",
            color_discrete_sequence=cores or ["#3B82F6", "#EF4444", "#10B981"],
        )
        hover = f"<b>%{{x}}</b><br>%{{fullData.name}}: {prefixo_y}%{{y:,.2f}}<extra></extra>"
        fig.update_traces(hovertemplate=hover)
    else:
        cor_lista = cores if isinstance(cores, list) else [cores or "#3B82F6"]
        fig = px.bar(
            df,
            x=col_x,
            y=col_y,
            text=col_y,
            color=col_x if len(cor_lista) > 1 else None,
            color_discrete_sequence=cor_lista,
        )
        fmt_texto = f"{prefixo_y}%{{text:,.2f}}" if prefixo_y == "R$ " else "%{text}"
        hover = (
            f"<b>%{{x}}</b><br>{prefixo_y}%{{y:,.2f}}<extra></extra>"
            if prefixo_y == "R$ "
            else "<b>%{x}</b><br>Total: %{y}<extra></extra>"
        )
        fig.update_traces(
            texttemplate=fmt_texto,
            textposition="outside",
            cliponaxis=False,
            hovertemplate=hover,
        )

    try:
        fig.update_traces(marker_cornerradius=6)
    except (ValueError, TypeError):
        pass

    fig.update_layout(
        height=altura,
        margin=dict(t=25, b=20, l=10, r=10),
        xaxis_title=None,
        yaxis_title=titulo_y,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=isinstance(col_y, list),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="center",
            x=0.5,
            title_text="",
        ),
        yaxis=dict(gridcolor="rgba(148, 163, 184, 0.2)"),
    )
    return fig


def grafico_linha_area(
    df,
    col_x,
    col_y,
    cor_linha="#6366F1",
    cor_area="rgba(99, 102, 241, 0.20)",
    prefixo_y="",
    titulo_y=None,
    altura=340,
):
    """Gráfico de linha suave com área preenchida."""
    fig = go.Figure()
    hover = (
        f"<b>%{{x}}</b><br>{prefixo_y}%{{y:,.2f}}<extra></extra>"
        if prefixo_y == "R$ "
        else "<b>%{x}</b><br>Total: %{y}<extra></extra>"
    )
    fig.add_trace(
        go.Scatter(
            x=df[col_x],
            y=df[col_y],
            mode="lines+markers",
            line=dict(color=cor_linha, width=3, shape="spline"),
            marker=dict(size=7, color=cor_linha),
            fill="tozeroy",
            fillcolor=cor_area,
            hovertemplate=hover,
        )
    )
    fig.update_layout(
        height=altura,
        margin=dict(t=20, b=20, l=10, r=10),
        xaxis_title=None,
        yaxis_title=titulo_y,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(gridcolor="rgba(148, 163, 184, 0.2)"),
        xaxis=dict(type="category"),
    )
    return fig