import streamlit as st
import pandas as pd
from web.notificacoes import notificar, exibir_notificacoes
from web.graficos import (
    grafico_pizza_status,
    grafico_barras,
    grafico_linha_area,
    agrupar_evolucao_diaria,
)
from autenticacao import listar_usuarios_acesso, definir_senha_motor
from setores.financeiro import (
    resumo_financeiro_motor,
    rentabilidade_produtos_motor,
    custos_estoque_motor,
    entregas_cancelamentos_motor,
)
from setores.delivery import buscar_entregas
from setores.telas.pedidos import listar_pedidos


def _aba_painel_executivo():
    st.subheader("Indicadores Executivos e Desempenho")

    opcoes_periodo = {
        "Hoje": "hoje",
        "Este mês": "mes",
        "Todo o período": "tudo",
    }
    escolha = st.radio(
        "Período de análise:",
        options=list(opcoes_periodo.keys()),
        horizontal=True,
        key="gerente_periodo",
    )
    periodo = opcoes_periodo[escolha]

    resumo = resumo_financeiro_motor(periodo)
    estoque_info = custos_estoque_motor(periodo)
    entregas_info = entregas_cancelamentos_motor(periodo)
    ranking = rentabilidade_produtos_motor(periodo)

    # Linha 1: KPIs principais
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Faturamento Bruto", f"R$ {resumo['faturamento_bruto']:.2f}")
    c2.metric(
        "Lucro Operacional",
        f"R$ {resumo['resultado_operacional']:.2f}",
        delta=f"Margem bruta: {resumo['margem_lucro_pct']:.1f}%",
    )
    c3.metric("Ticket Médio", f"R$ {resumo['ticket_medio']:.2f}")
    c4.metric(
        "Insumos Críticos",
        f"{estoque_info['insumos_criticos']} de {estoque_info['total_insumos_ativos']}",
        delta=f"Capital parado: R$ {estoque_info['valor_estoque_atual']:.2f}",
        delta_color="off",
    )

    st.divider()

    # gráfico de pizza status de pedidos
    pedidos_ativos = [dict(p) for p in listar_pedidos(apenas_ativos=True)]
    pedidos_hist = [dict(p) for p in listar_pedidos(apenas_ativos=False)]
    todos_pedidos = pedidos_ativos + pedidos_hist

    col_status, col_evol = st.columns([1, 1.3])

    with col_status:
        st.markdown("#### Distribuição de Pedidos por Status (%)")
        if todos_pedidos:
            mapa_labels = {
                "aprovado": "Aprovado",
                "em preparo": "Em Preparo",
                "saiu para entrega": "Saiu para Entrega",
                "concluido": "Concluído",
                "cancelado": "Cancelado",
            }
            df_st = (
                pd.Series([mapa_labels.get(p["status"], p["status"].capitalize()) for p in todos_pedidos])
                .value_counts()
                .reset_index()
            )
            df_st.columns = ["Status", "Quantidade"]
            fig_st = grafico_pizza_status(df_st, "Status", "Quantidade")
            st.plotly_chart(fig_st, use_container_width=True, key="ger_pizza_status")
        else:
            st.info("Nenhum pedido registrado para exibir o status.")

    with col_evol:
        st.markdown("#### Evolução do Faturamento Diário (R$)")
        concluidos = [p for p in pedidos_hist if p["status"] == "concluido"]
        df_evol = agrupar_evolucao_diaria(concluidos, col_data="data_hora", col_valor="valor_total")
        if not df_evol.empty:
            fig_evol = grafico_linha_area(
                df_evol,
                col_x="Data",
                col_y="Valor",
                cor_linha="#6366F1",
                cor_area="rgba(99, 102, 241, 0.20)",
                prefixo_y="R$ ",
                titulo_y="Faturamento (R$)",
            )
            st.plotly_chart(fig_evol, use_container_width=True, key="ger_area_faturamento")
        else:
            st.info("Nenhum pedido concluído para montar a curva de evolução.")

    st.divider()

    # grafico de barra rentabilidade
    col_graf1, col_graf2 = st.columns(2)

    with col_graf1:
        st.markdown("#### Receita, Custo e Lucro por Produto")
        if ranking:
            df_prod = pd.DataFrame(ranking).rename(
                columns={
                    "nome": "Produto",
                    "receita_total": "Receita (R$)",
                    "custo_total": "Custo (R$)",
                    "lucro_total": "Lucro (R$)",
                }
            )
            fig_prod = grafico_barras(
                df_prod,
                col_x="Produto",
                col_y=["Receita (R$)", "Custo (R$)", "Lucro (R$)"],
                cores=["#3B82F6", "#F59E0B", "#10B981"],
                prefixo_y="R$ ",
                titulo_y="Valor (R$)",
                agrupado=True,
            )
            st.plotly_chart(fig_prod, use_container_width=True, key="ger_bar_prod")
        else:
            st.info("Nenhum pedido concluído neste período para gerar o gráfico de produtos.")

    with col_graf2:
        st.markdown("#### Entregas Concluídas por Bairro")
        if entregas_info["bairros"]:
            df_bairros = pd.DataFrame(entregas_info["bairros"]).rename(
                columns={
                    "bairro": "Bairro",
                    "qtd_entregas": "Entregas",
                    "total_taxas": "Taxas (R$)",
                }
            )
            fig_bairros = grafico_barras(
                df_bairros,
                col_x="Bairro",
                col_y="Entregas",
                cores="#8B5CF6",
                titulo_y="Entregas",
            )
            st.plotly_chart(fig_bairros, use_container_width=True, key="ger_bar_bairros")
        else:
            st.info("Nenhuma entrega concluída neste período.")

    # tabela de engenharia de cardápio
    if ranking:
        st.markdown("#### Engenharia de Cardápio (Volume vs. Margem)")
        df_tabela = pd.DataFrame(ranking)[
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


def _aba_gerenciar_senhas():
    st.subheader("Controle de Senhas das Áreas")

    usuarios = [dict(u) for u in listar_usuarios_acesso()]
    col_tabela, col_form = st.columns([1, 1.2])

    with col_tabela:
        st.markdown("#### Status Atual dos Perfis")
        dados_tabela = [
            {
                "Tipo": u["tipo"],
                "Perfil": u["usuario"].capitalize(),
                "Status": "🟢 Ativo" if u["configurada"] == 1 else "🔴 Bloqueado",
            }
            for u in usuarios
        ]
        st.dataframe(dados_tabela, use_container_width=True, hide_index=True)

    with col_form:
        st.markdown("#### Criar ou Redefinir Senha")
        opcoes = [u["usuario"] for u in usuarios]
        perfil_alvo = st.selectbox(
            "Selecione o perfil:",
            options=opcoes,
            format_func=lambda nome: nome.capitalize(),
        )

        with st.form("form_senha_gerente", clear_on_submit=True):
            nova_senha = st.text_input("Nova senha (mín. 4 caracteres)", type="password")
            confirmacao = st.text_input("Confirme a nova senha", type="password")
            salvar = st.form_submit_button("Salvar Nova Senha", type="primary", use_container_width=True)

        if salvar:
            if nova_senha != confirmacao:
                st.error("❌ As senhas não coincidem.")
            else:
                sucesso, mensagem = definir_senha_motor(perfil_alvo, nova_senha)
                if sucesso:
                    notificar(mensagem, "sucesso")
                    st.rerun()
                else:
                    st.error(f"❌ {mensagem}")


def _aba_contingencia_delivery():
    st.subheader("Contingência — Códigos de Confirmação em Rota")
    st.caption("Consulte aqui o código de 4 dígitos caso o entregador ou cliente precise confirmar uma entrega ativa.")

    entregas_ativas = [dict(e) for e in buscar_entregas(apenas_ativas=True)]
    em_rota = [e for e in entregas_ativas if e["status"] == "saiu para entrega"]

    if not em_rota:
        st.info("Nenhum pedido em rota ('saiu para entrega') no momento.")
        return

    tabela = [
        {
            "Pedido": f"#PED{e['id']:03d}",
            "Cliente": e["cliente"],
            "Bairro": e["bairro"],
            "Itens": e["itens_resumo"],
            "Total (R$)": f"R$ {e['valor_total']:.2f}",
            "Código do Cliente": e["codigo_confirmacao"],
        }
        for e in em_rota
    ]
    st.dataframe(tabela, use_container_width=True, hide_index=True)


def tela_gerente():
    st.title("👔 Painel do Gerente")
    exibir_notificacoes()

    aba = st.radio(
        "Seção do Gerente:",
        options=[
            "📊 Painel Executivo",
            "🔐 Gerenciar Senhas",
            "🛵 Códigos de Entrega",
        ],
        horizontal=True,
        key="nav_gerente_principal",
        label_visibility="collapsed",
    )
    st.divider()

    if aba == "📊 Painel Executivo":
        _aba_painel_executivo()
    elif aba == "🔐 Gerenciar Senhas":
        _aba_gerenciar_senhas()
    elif aba == "🛵 Códigos de Entrega":
        _aba_contingencia_delivery()