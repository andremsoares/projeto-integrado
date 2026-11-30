import streamlit as st
import pandas as pd
from web.notificacoes import exibir_notificacoes
from web.estilo import renderizar_kpi_card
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

    # Linha 1: Cards KPI em destaque com dados reais do período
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
                "Custo Produção (CMV)",
                "Perdas Estoque",
                "Resultado Operacional",
            ],
            "Valor (R$)": [
                dados["receita_produtos"],
                dados["custo_producao"],
                dados["perdas_estoque"],
                dados["resultado_operacional"],
            ],
        })
        st.bar_chart(df_comp.set_index("Indicador"))


def _aba_formas_pagamento(periodo):
    st.subheader("Faturamento por Forma de Pagamento")
    dados = faturamento_pagamento_motor(periodo)

    if not dados:
        st.info("Nenhum pedido concluído encontrado para este período.")
        return

    df = pd.DataFrame(dados)
    df["forma_pagamento"] = df["forma_pagamento"].str.capitalize()

    col_graf, col_tab = st.columns([1.1, 1])

    with col_graf:
        st.markdown("#### Total Recebido por Meio de Pagamento (R$)")
        st.bar_chart(df.set_index("forma_pagamento")[["total_recebido"]])

    with col_tab:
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
    st.bar_chart(df_graf.set_index("Produto")[["Receita (R$)", "Custo (R$)", "Lucro (R$)"]])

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

    col_pos, col_graf = st.columns([1, 1.3])

    with col_pos:
        st.markdown("#### Posição Atual do Estoque")
        st.metric("Capital Parado em Estoque", f"R$ {dados['valor_estoque_atual']:.2f}")
        st.metric("Insumos Ativos Cadastrados", dados["total_insumos_ativos"])
        st.metric("Insumos em Nível Crítico", dados["insumos_criticos"])

    with col_graf:
        st.markdown("#### Movimentação Financeira de Insumos no Período (R$)")
        df_mov = pd.DataFrame({
            "Tipo": ["Compras (Entrada)", "Saída por Venda", "Perdas / Descartes", "Estornos"],
            "Valor (R$)": [
                dados["total_compras"],
                dados["total_saida_vendas"],
                dados["total_perdas"],
                dados["total_estornos"],
            ],
        })
        st.bar_chart(df_mov.set_index("Tipo"))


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

    st.markdown("#### Taxas e Volume de Entregas por Bairro")
    if dados["bairros"]:
        df_bairros = pd.DataFrame(dados["bairros"]).rename(
            columns={
                "bairro": "Bairro",
                "qtd_entregas": "Entregas",
                "total_taxas": "Total Taxas (R$)",
            }
        )
        col_g, col_t = st.columns([1.2, 1])
        with col_g:
            st.bar_chart(df_bairros.set_index("Bairro")[["Total Taxas (R$)"]])
        with col_t:
            st.dataframe(df_bairros, use_container_width=True, hide_index=True)
    else:
        st.info("Nenhuma entrega concluída neste período.")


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

    aba1, aba2, aba3, aba4, aba5 = st.tabs([
        "📊 Fechamento de Caixa",
        "💳 Formas de Pagamento",
        "🏆 Rentabilidade por Produto",
        "📦 Custos e Perdas",
        "🛵 Entregas e Cancelamentos",
    ])

    with aba1:
        _aba_fechamento_caixa(periodo)
    with aba2:
        _aba_formas_pagamento(periodo)
    with aba3:
        _aba_rentabilidade_produtos(periodo)
    with aba4:
        _aba_custos_estoque(periodo)
    with aba5:
        _aba_entregas_cancelamentos(periodo)