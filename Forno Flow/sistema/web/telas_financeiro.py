import streamlit as st
import pandas as pd
from web.notificacoes import exibir_notificacoes
from web.estilo import renderizar_kpi_card
from web.graficos import grafico_pizza_status, grafico_barras
from setores.financeiro import (
    resumo_financeiro_motor,
    faturamento_pagamento_motor,
    rentabilidade_produtos_motor,
    custos_estoque_motor,
    entregas_cancelamentos_motor,
)


def _aba_fechamento_caixa(periodo):
    st.subheader("Resumo Financeiro e Fechamento de Caixa")
    dados = resumo_financeiro_motor(periodo)

    # cards e kpi em destaque
    c1, c2, c3 = st.columns(3)
    with c1:
        renderizar_kpi_card(
            "Pedidos Concluídos",
            f"{dados['qtd_pedidos']}",
            f"Faturamento bruto: R$ {dados['faturamento_bruto']:.2f}",
            cor="roxo",
            icone="🛒",
        )
    with c2:
        renderizar_kpi_card(
            "Resultado Operacional",
            f"R$ {dados['resultado_operacional']:.2f}",
            f"Margem bruta: {dados['margem_lucro_pct']:.1f}%",
            cor="verde",
            icone="📈",
        )
    with c3:
        renderizar_kpi_card(
            "Ticket Médio",
            f"R$ {dados['ticket_medio']:.2f}",
            "Valor médio por pedido",
            cor="laranja",
            icone="🍕",
        )

    st.divider()

    col_dre, col_graf = st.columns([1.1, 1])

    with col_dre:
        st.markdown("#### Demonstrativo de Resultado (DRE Simplificada)")
        tabela_dre = [
            {"Descrição": "(+) Faturamento Bruto", "Valor (R$)": f"R$ {dados['faturamento_bruto']:.2f}"},
            {"Descrição": "(-) Taxas de Entrega (Repasse)", "Valor (R$)": f"R$ {dados['total_taxas_entrega']:.2f}"},
            {"Descrição": "(=) Receita Líquida de Produtos", "Valor (R$)": f"R$ {dados['receita_produtos']:.2f}"},
            {"Descrição": "(-) Custo de Produção (CMV)", "Valor (R$)": f"R$ {dados['custo_producao']:.2f}"},
            {"Descrição": "(=) Lucro Bruto", "Valor (R$)": f"R$ {dados['lucro_bruto']:.2f}"},
            {"Descrição": "(-) Perdas e Descartes de Estoque", "Valor (R$)": f"R$ {dados['perdas_estoque']:.2f}"},
            {"Descrição": "(=) Resultado Operacional", "Valor (R$)": f"R$ {dados['resultado_operacional']:.2f}"},
        ]
        st.dataframe(tabela_dre, use_container_width=True, hide_index=True)

    with col_graf:
        st.markdown("#### Composição do Resultado (R$)")
        df_comp = pd.DataFrame({
            "Indicador": [
                "Receita Produtos",
                "Custo (CMV)",
                "Perdas Estoque",
                "Resultado Operacional",
            ],
            "Valor": [
                dados["receita_produtos"],
                dados["custo_producao"],
                dados["perdas_estoque"],
                dados["resultado_operacional"],
            ],
        })
        fig_comp = grafico_barras(
            df_comp,
            col_x="Indicador",
            col_y="Valor",
            cores=["#3B82F6", "#F59E0B", "#EF4444", "#10B981"],
            prefixo_y="R$ ",
            titulo_y="Valor (R$)",
        )
        st.plotly_chart(fig_comp, use_container_width=True, key="fin_bar_dre")


def _aba_formas_pagamento(periodo):
    st.subheader("Faturamento por Forma de Pagamento")
    dados = faturamento_pagamento_motor(periodo)

    if not dados:
        st.info("Nenhum pedido concluído encontrado para este período.")
        return

    df = pd.DataFrame(dados)
    df["forma_pagamento"] = df["forma_pagamento"].str.capitalize()

    col_pizza, col_bar = st.columns(2)

    with col_pizza:
        st.markdown("#### Participação por Meio de Pagamento (%)")
        fig_pizza = grafico_pizza_status(
            df,
            col_nome="forma_pagamento",
            col_valor="total_recebido",
            prefixo_valor="R$ ",
        )
        st.plotly_chart(fig_pizza, use_container_width=True, key="fin_pizza_pag")

    with col_bar:
        st.markdown("#### Total Recebido por Meio de Pagamento (R$)")
        fig_bar = grafico_barras(
            df,
            col_x="forma_pagamento",
            col_y="total_recebido",
            cores="#6366F1",
            prefixo_y="R$ ",
            titulo_y="Recebido (R$)",
        )
        st.plotly_chart(fig_bar, use_container_width=True, key="fin_bar_pag")

    st.markdown("#### Detalhamento para Conferência de Caixa")
    df_exibicao = df.rename(
        columns={
            "forma_pagamento": "Forma de Pagamento",
            "qtd_pedidos": "Pedidos",
            "total_recebido": "Total Recebido (R$)",
            "percentual": "Participação (%)",
        }
    )
    st.dataframe(df_exibicao, use_container_width=True, hide_index=True)


def _aba_rentabilidade_produtos(periodo):
    st.subheader("Rentabilidade por Produto (Ranking)")
    ranking = rentabilidade_produtos_motor(periodo)

    if not ranking:
        st.info("Nenhum item vendido em pedidos concluídos neste período.")
        return

    df = pd.DataFrame(ranking)

    st.markdown("#### Comparativo de Receita, Custo e Lucro por Item")
    df_graf = df.rename(
        columns={
            "nome": "Produto",
            "receita_total": "Receita (R$)",
            "custo_total": "Custo (R$)",
            "lucro_total": "Lucro (R$)",
        }
    )
    fig_rent = grafico_barras(
        df_graf,
        col_x="Produto",
        col_y=["Receita (R$)", "Custo (R$)", "Lucro (R$)"],
        cores=["#3B82F6", "#F59E0B", "#10B981"],
        prefixo_y="R$ ",
        titulo_y="Valor (R$)",
        agrupado=True,
    )
    st.plotly_chart(fig_rent, use_container_width=True, key="fin_bar_rent")

    st.markdown("#### Tabela Completa de Margem por Produto")
    df_tabela = df[
        ["nome", "categoria", "qtd_vendida", "receita_total", "custo_total", "lucro_total", "margem_pct"]
    ].rename(
        columns={
            "nome": "Produto",
            "categoria": "Categoria",
            "qtd_vendida": "Qtd Vendida",
            "receita_total": "Receita (R$)",
            "custo_total": "Custo (R$)",
            "lucro_total": "Lucro (R$)",
            "margem_pct": "Margem (%)",
        }
    )
    st.dataframe(df_tabela, use_container_width=True, hide_index=True)


def _aba_custos_estoque(periodo):
    st.subheader("Custos de Compras, Perdas e Capital em Estoque")
    dados = custos_estoque_motor(periodo)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Compras (Entradas)", f"R$ {dados['total_compras']:.2f}", delta=f"{dados['qtd_compras']} registro(s)", delta_color="off")
    c2.metric("Consumo em Vendas", f"R$ {dados['total_saida_vendas']:.2f}")
    c3.metric("Prejuízo com Perdas", f"R$ {dados['total_perdas']:.2f}", delta=f"{dados['qtd_perdas']} registro(s)", delta_color="inverse")
    c4.metric("Insumos Estornados", f"R$ {dados['total_estornos']:.2f}")

    st.divider()

    col_pos, col_pizza, col_graf = st.columns([0.85, 1, 1.25])

    with col_pos:
        st.markdown("#### Posição Atual")
        st.metric("Capital Parado", f"R$ {dados['valor_estoque_atual']:.2f}")
        st.metric("Insumos Ativos", dados["total_insumos_ativos"])
        st.metric("Nível Crítico", dados["insumos_criticos"])

    with col_pizza:
        st.markdown("#### Status dos Insumos (%)")
        total_ativos = dados["total_insumos_ativos"]
        criticos = dados["insumos_criticos"]
        if total_ativos > 0:
            df_saude = pd.DataFrame({
                "Status": ["Normais", "Críticos"],
                "Quantidade": [max(0, total_ativos - criticos), criticos],
            })
            df_saude = df_saude[df_saude["Quantidade"] > 0]
            fig_saude = grafico_pizza_status(df_saude, "Status", "Quantidade", altura=300)
            st.plotly_chart(fig_saude, use_container_width=True, key="fin_pizza_estoque")
        else:
            st.info("Nenhum insumo ativo.")

    with col_graf:
        st.markdown("#### Movimentação de Insumos (R$)")
        df_mov = pd.DataFrame({
            "Tipo": ["Compras", "Saída Venda", "Perdas", "Estornos"],
            "Valor": [
                dados["total_compras"],
                dados["total_saida_vendas"],
                dados["total_perdas"],
                dados["total_estornos"],
            ],
        })
        fig_mov = grafico_barras(
            df_mov,
            col_x="Tipo",
            col_y="Valor",
            cores=["#10B981", "#3B82F6", "#EF4444", "#8B5CF6"],
            prefixo_y="R$ ",
            titulo_y="Valor (R$)",
            altura=300,
        )
        st.plotly_chart(fig_mov, use_container_width=True, key="fin_bar_mov")


def _aba_entregas_cancelamentos(periodo):
    st.subheader("Relatório de Entregas, Taxas e Cancelamentos")
    dados = entregas_cancelamentos_motor(periodo)

    ent = dados["entrega"]
    ret = dados["retirada"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Pedidos Entrega", ent["qtd_pedidos"], delta=f"R$ {ent['total_faturado']:.2f}", delta_color="off")
    c2.metric("Taxas de Entrega", f"R$ {ent['total_taxas']:.2f}")
    c3.metric("Pedidos Retirada", ret["qtd_pedidos"], delta=f"R$ {ret['total_faturado']:.2f}", delta_color="off")
    c4.metric(
        "Pedidos Cancelados",
        dados["qtd_cancelados"],
        delta=f"R$ {dados['valor_cancelado']:.2f} perdidos",
        delta_color="inverse",
    )

    st.divider()

    col_pizza, col_bairros = st.columns([1, 1.3])

    with col_pizza:
        st.markdown("#### Status / Modalidade dos Pedidos (%)")
        df_mod = pd.DataFrame({
            "Status": ["Entregas", "Retiradas", "Cancelados"],
            "Quantidade": [ent["qtd_pedidos"], ret["qtd_pedidos"], dados["qtd_cancelados"]],
        })
        df_mod = df_mod[df_mod["Quantidade"] > 0]
        if not df_mod.empty:
            fig_mod = grafico_pizza_status(df_mod, "Status", "Quantidade")
            st.plotly_chart(fig_mod, use_container_width=True, key="fin_pizza_ent_canc")
        else:
            st.info("Nenhum pedido registrado neste período.")

    with col_bairros:
        st.markdown("#### Taxas de Entrega por Bairro (R$)")
        if dados["bairros"]:
            df_bairros = pd.DataFrame(dados["bairros"]).rename(
                columns={
                    "bairro": "Bairro",
                    "qtd_entregas": "Entregas",
                    "total_taxas": "Total Taxas (R$)",
                }
            )
            fig_b = grafico_barras(
                df_bairros,
                col_x="Bairro",
                col_y="Total Taxas (R$)",
                cores="#8B5CF6",
                prefixo_y="R$ ",
                titulo_y="Taxas (R$)",
            )
            st.plotly_chart(fig_b, use_container_width=True, key="fin_bar_bairros")
        else:
            st.info("Nenhuma entrega concluída neste período.")

    if dados["bairros"]:
        st.markdown("#### Detalhamento por Bairro")
        df_bairros_tab = pd.DataFrame(dados["bairros"]).rename(
            columns={
                "bairro": "Bairro",
                "qtd_entregas": "Entregas",
                "total_taxas": "Total Taxas (R$)",
            }
        )
        st.dataframe(df_bairros_tab, use_container_width=True, hide_index=True)


def tela_financeiro():
    st.title("💰 Aba Financeiro")
    exibir_notificacoes()

    opcoes_periodo = {
        "Hoje": "hoje",
        "Este mês": "mes",
        "Todo o período": "tudo",
    }
    escolha = st.radio(
        "Filtro de período:",
        options=list(opcoes_periodo.keys()),
        horizontal=True,
        key="financeiro_periodo",
    )
    periodo = opcoes_periodo[escolha]

    st.divider()

    aba = st.radio(
        "Seção do Financeiro:",
        options=[
            "📊 Fechamento de Caixa",
            "💳 Formas de Pagamento",
            "🏆 Rentabilidade por Produto",
            "📦 Custos e Perdas",
            "🛵 Entregas e Cancelamentos",
        ],
        horizontal=True,
        key="nav_financeiro_principal",
        label_visibility="collapsed",
    )
    st.divider()

    if aba == "📊 Fechamento de Caixa":
        _aba_fechamento_caixa(periodo)
    elif aba == "💳 Formas de Pagamento":
        _aba_formas_pagamento(periodo)
    elif aba == "🏆 Rentabilidade por Produto":
        _aba_rentabilidade_produtos(periodo)
    elif aba == "📦 Custos e Perdas":
        _aba_custos_estoque(periodo)
    elif aba == "🛵 Entregas e Cancelamentos":
        _aba_entregas_cancelamentos(periodo)