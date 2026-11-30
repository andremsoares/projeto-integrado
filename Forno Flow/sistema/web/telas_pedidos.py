import streamlit as st
import pandas as pd
from web.notificacoes import notificar
from web.graficos import (
    grafico_pizza_status,
    grafico_linha_area,
    agrupar_evolucao_diaria,
)
from setores.telas.receitas import listar_produtos_ativos
from setores.telas.pedidos import (
    registrar_pedido_motor,
    listar_pedidos,
    avancar_status_motor,
    cancelar_pedido_motor,
    calcular_valor_pedido,
)


def _aba_registrar_pedido():
    st.subheader("Registrar Novo Pedido")

    cardapio = listar_produtos_ativos()
    if not cardapio:
        st.warning("Nenhum produto ativo no cardápio. Cadastre produtos na aba Receitas antes de registrar pedidos.")
        return

    disponiveis = [p for p in cardapio if p["disponivel"] > 0]
    esgotados = [p for p in cardapio if p["disponivel"] == 0]

    if esgotados:
        nomes_esgotados = ", ".join(p["nome"] for p in esgotados)
        st.caption(f"⚠️ Produtos temporariamente esgotados por falta de insumos: {nomes_esgotados}")

    if not disponiveis:
        st.error("Todos os produtos do cardápio estão esgotados no momento. Reponha o estoque para vender.")
        return

    if "carrinho_pedidos" not in st.session_state:
        st.session_state["carrinho_pedidos"] = {}

    mapa_disp = {p["id"]: p for p in disponiveis}

    col_carrinho, col_checkout = st.columns([1.2, 1])

    with col_carrinho:
        st.markdown("#### 1. Montar Itens do Pedido")
        c_prod, c_qtd = st.columns([1.6, 0.8])

        with c_prod:
            prod_id = st.selectbox(
                "Produto disponível:",
                options=list(mapa_disp.keys()),
                format_func=lambda idx: (
                    f"{mapa_disp[idx]['nome']} — R$ {mapa_disp[idx]['preco']:.2f} "
                    f"(Disp: {mapa_disp[idx]['disponivel']} un)"
                ),
                key="ped_sel_prod",
            )

        max_disp = mapa_disp[prod_id]["disponivel"]
        with c_qtd:
            qtd = st.number_input(
                "Qtd:",
                min_value=1,
                max_value=max(1, max_disp),
                value=1,
                step=1,
                key="ped_sel_qtd",
            )

        b_add, b_limpar = st.columns(2)
        if b_add.button("➕ Adicionar Item", use_container_width=True):
            atual = st.session_state["carrinho_pedidos"].get(prod_id, 0)
            nova_qtd = atual + qtd
            if nova_qtd > max_disp:
                st.warning(f"⚠️ Limite disponível para '{mapa_disp[prod_id]['nome']}': {max_disp} un.")
            else:
                st.session_state["carrinho_pedidos"][prod_id] = nova_qtd
                notificar(f"{qtd}x {mapa_disp[prod_id]['nome']} adicionado ao carrinho.", "sucesso")
                st.rerun()

        if b_limpar.button("🗑️ Limpar Carrinho", use_container_width=True):
            st.session_state["carrinho_pedidos"] = {}
            notificar("Carrinho limpo.", "aviso")
            st.rerun()

        st.divider()
        carrinho = st.session_state["carrinho_pedidos"]
        subtotal = 0.0

        if not carrinho:
            st.info("Nenhum item adicionado ao carrinho ainda.")
        else:
            st.markdown("#### Itens Selecionados")
            for pid, q in list(carrinho.items()):
                if pid not in mapa_disp:
                    del st.session_state["carrinho_pedidos"][pid]
                    continue

                info = mapa_disp[pid]
                total_item = round(info["preco"] * q, 2)
                subtotal += total_item

                ci1, ci2, ci3 = st.columns([2.2, 1, 0.5])
                ci1.write(f"**{q}x** {info['nome']} (R$ {info['preco']:.2f}/un)")
                ci2.write(f"R$ {total_item:.2f}")
                if ci3.button("✖", key=f"rem_item_{pid}", help="Remover item"):
                    del st.session_state["carrinho_pedidos"][pid]
                    notificar(f"'{info['nome']}' removido do carrinho.", "aviso")
                    st.rerun()

            subtotal = round(subtotal, 2)
            st.metric("Subtotal dos Produtos", f"R$ {subtotal:.2f}")

    with col_checkout:
        st.markdown("#### 2. Dados do Cliente e Entrega")
        cliente = st.text_input("Nome do cliente:", key="ped_cliente")

        forma_pagamento = st.selectbox(
            "Forma de pagamento:",
            options=["pix", "dinheiro", "crédito", "débito"],
            format_func=lambda f: f.capitalize(),
            key="ped_pagamento",
        )

        tipo_entrega = st.radio(
            "Modalidade:",
            options=["retirada", "entrega"],
            format_func=lambda t: "🏪 Retirada no Balcão" if t == "retirada" else "🛵 Entrega (Delivery)",
            horizontal=True,
            key="ped_tipo_entrega",
        )

        bairro = None
        taxa_entrega = 0.0

        if tipo_entrega == "entrega":
            bairro = st.text_input("Bairro de entrega:", key="ped_bairro")
            taxa_entrega = st.number_input(
                "Taxa de entrega (R$):",
                min_value=0.0,
                value=5.0,
                step=1.0,
                key="ped_taxa",
            )

        total_final = calcular_valor_pedido(subtotal, taxa_entrega)
        st.divider()
        st.metric("Total Final do Pedido", f"R$ {total_final:.2f}")

        if st.button("✅ Aprovar e Enviar para Cozinha", type="primary", use_container_width=True):
            itens_lista = list(st.session_state["carrinho_pedidos"].items())
            ok, msg = registrar_pedido_motor(
                cliente=cliente,
                itens=itens_lista,
                forma_pagamento=forma_pagamento,
                tipo_entrega=tipo_entrega,
                bairro=bairro,
                taxa_entrega=taxa_entrega,
            )
            if ok:
                st.session_state["carrinho_pedidos"] = {}
                notificar(msg, "sucesso")
                st.rerun()
            else:
                st.error(f"❌ {msg}")


def _aba_fila_ativos():
    st.subheader("Fila de Pedidos em Andamento")

    ativos = [dict(p) for p in listar_pedidos(apenas_ativos=True)]
    if not ativos:
        st.info("Nenhum pedido em andamento na cozinha no momento.")
        return

    qtd_aprovados = sum(1 for p in ativos if p["status"] == "aprovado")
    qtd_preparo = sum(1 for p in ativos if p["status"] == "em preparo")
    qtd_rota = sum(1 for p in ativos if p["status"] == "saiu para entrega")

    col_kpi, col_pizza = st.columns([1.2, 1])

    with col_kpi:
        c1, c2, c3 = st.columns(3)
        c1.metric("🟡 Aguardando Início", qtd_aprovados)
        c2.metric("🔥 Em Preparo", qtd_preparo)
        c3.metric("🛵 Saiu para Entrega", qtd_rota)

    with col_pizza:
        df_fila = pd.DataFrame({
            "Status": ["Aprovado", "Em Preparo", "Saiu para Entrega"],
            "Quantidade": [qtd_aprovados, qtd_preparo, qtd_rota],
        })
        df_fila = df_fila[df_fila["Quantidade"] > 0]
        if not df_fila.empty:
            fig_fila = grafico_pizza_status(df_fila, "Status", "Quantidade", altura=260)
            st.plotly_chart(fig_fila, use_container_width=True, key="ped_pizza_fila")

    st.divider()

    badges_status = {
        "aprovado": "🟡 APROVADO",
        "em preparo": "🔥 EM PREPARO",
        "saiu para entrega": "🛵 SAIU PARA ENTREGA",
    }

    for ped in ativos:
        pid = ped["id"]
        status = ped["status"]
        modalidade = (
            f"🛵 Entrega ({ped['bairro']})"
            if ped["tipo_entrega"] == "entrega"
            else "🏪 Retirada"
        )

        with st.container(border=True):
            col_info, col_acoes = st.columns([2.3, 1.2])

            with col_info:
                st.markdown(
                    f"### #PED{pid:03d} — {ped['cliente']}  |  {badges_status.get(status, status.upper())}"
                )
                st.write(f"**Itens:** {ped['itens_resumo']}")
                st.caption(
                    f"{modalidade}  •  Pagamento: {ped['forma_pagamento'].capitalize()}  •  "
                    f"Total: R$ {ped['valor_total']:.2f}  •  {ped['data_hora']}"
                )

            with col_acoes:
                if status == "aprovado":
                    if st.button("🔥 Iniciar Preparo", key=f"av_{pid}", type="primary", use_container_width=True):
                        ok, res = avancar_status_motor(pid)
                        if ok:
                            notificar(f"#PED{pid:03d} agora está EM PREPARO!", "sucesso")
                            st.rerun()
                        else:
                            st.error(f"❌ {res}")
                elif status == "em preparo":
                    if ped["tipo_entrega"] == "retirada":
                        if st.button("✅ Concluir Retirada", key=f"av_{pid}", type="primary", use_container_width=True):
                            ok, res = avancar_status_motor(pid)
                            if ok:
                                notificar(f"Retirada do pedido #PED{pid:03d} concluída!", "sucesso")
                                st.rerun()
                            else:
                                st.error(f"❌ {res}")
                    else:
                        st.info("Pronto para liberação na **Aba Delivery**.")
                elif status == "saiu para entrega":
                    st.info("Em rota. Conclusão com código na **Aba Delivery**.")

                with st.popover("❌ Cancelar Pedido", use_container_width=True):
                    if status == "aprovado":
                        st.warning("Como ainda está **aprovado**, os insumos serão **devolvidos** ao estoque.")
                    else:
                        st.error(
                            f"Como já está **{status}**, os insumos **NÃO** serão estornados ao estoque."
                        )
                    if st.button("Confirmar Cancelamento", key=f"conf_canc_{pid}", type="primary", use_container_width=True):
                        ok, msg = cancelar_pedido_motor(pid)
                        if ok:
                            notificar(msg, "aviso")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")


def _aba_historico_pedidos():
    st.subheader("Histórico de Pedidos (Concluídos e Cancelados)")

    historico = [dict(p) for p in listar_pedidos(apenas_ativos=False)]
    if not historico:
        st.info("Nenhum pedido concluído ou cancelado até o momento.")
        return

    # gráficos do histórico, pizza e linha com área preenchida
    col_g1, col_g2 = st.columns([1, 1.4])

    with col_g1:
        st.markdown("#### Status dos Pedidos (%)")
        qtd_conc = sum(1 for p in historico if p["status"] == "concluido")
        qtd_canc = sum(1 for p in historico if p["status"] == "cancelado")
        df_st = pd.DataFrame({
            "Status": ["Concluído", "Cancelado"],
            "Quantidade": [qtd_conc, qtd_canc],
        })
        df_st = df_st[df_st["Quantidade"] > 0]
        if not df_st.empty:
            fig_st = grafico_pizza_status(df_st, "Status", "Quantidade", altura=300)
            st.plotly_chart(fig_st, use_container_width=True, key="ped_pizza_hist")

    with col_g2:
        st.markdown("#### Evolução Diária de Vendas Concluídas (R$)")
        concluidos = [p for p in historico if p["status"] == "concluido"]
        df_evol = agrupar_evolucao_diaria(concluidos, col_data="data_hora", col_valor="valor_total")
        if not df_evol.empty:
            fig_evol = grafico_linha_area(
                df_evol,
                col_x="Data",
                col_y="Valor",
                cor_linha="#10B981",
                cor_area="rgba(16, 185, 129, 0.20)",
                prefixo_y="R$ ",
                titulo_y="Total (R$)",
                altura=300,
            )
            st.plotly_chart(fig_evol, use_container_width=True, key="ped_area_hist")
        else:
            st.info("Sem pedidos concluídos para exibir a evolução.")

    st.divider()

    col_f1, col_f2 = st.columns([1, 1.5])
    with col_f1:
        filtro_status = st.selectbox(
            "Filtrar por status:",
            options=["todos", "concluido", "cancelado"],
            format_func=lambda s: {"todos": "Todos", "concluido": "Concluídos", "cancelado": "Cancelados"}[s],
            key="hist_ped_status",
        )
    with col_f2:
        busca_cliente = st.text_input("Buscar por cliente:", key="hist_ped_cliente").strip().lower()

    filtrados = []
    for p in historico:
        if filtro_status != "todos" and p["status"] != filtro_status:
            continue
        if busca_cliente and busca_cliente not in p["cliente"].lower():
            continue
        filtrados.append({
            "Pedido": f"#PED{p['id']:03d}",
            "Status": "✅ Concluído" if p["status"] == "concluido" else "❌ Cancelado",
            "Cliente": p["cliente"],
            "Itens": p["itens_resumo"],
            "Modalidade": f"Entrega ({p['bairro']})" if p["tipo_entrega"] == "entrega" else "Retirada",
            "Pagamento": p["forma_pagamento"].capitalize(),
            "Total (R$)": f"R$ {p['valor_total']:.2f}",
            "Data/Hora": p["data_hora"],
        })

    if not filtrados:
        st.info("Nenhum pedido corresponde aos filtros selecionados.")
    else:
        st.dataframe(filtrados, use_container_width=True, hide_index=True)


def secao_pedidos():
    st.subheader("Gestão de Pedidos")

    sub = st.radio(
        "Sub-seção Pedidos:",
        options=[
            "🛒 Novo Pedido",
            "🔥 Fila Ativa",
            "📜 Histórico",
        ],
        horizontal=True,
        key="nav_cozinha_pedidos",
        label_visibility="collapsed",
    )
    st.divider()

    if sub == "🛒 Novo Pedido":
        _aba_registrar_pedido()
    elif sub == "🔥 Fila Ativa":
        _aba_fila_ativos()
    elif sub == "📜 Histórico":
        _aba_historico_pedidos()