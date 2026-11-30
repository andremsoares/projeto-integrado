import streamlit as st
from web.notificacoes import notificar, exibir_notificacoes
from setores.delivery import buscar_entregas
from setores.telas.pedidos import (
    liberar_entrega_motor,
    concluir_entrega_com_codigo_motor,
)


def _aba_operacao_entregas():
    st.subheader("Fila e Operação de Entregas")

    # Exibe em destaque o último código gerado para não sumir após o st.rerun()
    ultimo_codigo = st.session_state.get("ultimo_codigo_delivery")
    if ultimo_codigo:
        col_msg, col_fechar = st.columns([4, 1])
        with col_msg:
            st.success(
                f"🚀 Entrega do pedido **#PED{ultimo_codigo['pedido_id']:03d}** liberada! "
                f"Código de confirmação do cliente: **{ultimo_codigo['codigo']}**"
            )
        with col_fechar:
            if st.button("Dispensar aviso", key="fechar_aviso_cod", use_container_width=True):
                st.session_state["ultimo_codigo_delivery"] = None
                st.rerun()

    filtro_bairro = st.text_input(
        "Filtrar fila por bairro (deixe em branco para ver todos):",
        key="deliv_filtro_bairro",
    ).strip()

    entregas = [dict(e) for e in buscar_entregas(apenas_ativas=True, bairro=filtro_bairro)]

    em_rota = [e for e in entregas if e["status"] == "saiu para entrega"]
    aguardando_delivery = [e for e in entregas if e["status"] == "em preparo"]
    aguardando_cozinha = [e for e in entregas if e["status"] == "aprovado"]

    c1, c2, c3 = st.columns(3)
    c1.metric("🛵 Em Rota (Saiu para Entrega)", len(em_rota))
    c2.metric("📦 Prontos para Liberar (Em Preparo)", len(aguardando_delivery))
    c3.metric("👨‍🍳 Aguardando Cozinha (Aprovado)", len(aguardando_cozinha))

    st.divider()

    # 1. Pedidos em rota (aguardando validação do código de 4 dígitos)
    st.markdown("### 🛵 Em Rota — Concluir Entrega com Código")
    if not em_rota:
        st.info("Nenhum pedido na rua no momento.")
    else:
        for item in em_rota:
            pid = item["id"]
            with st.container(border=True):
                col_info, col_acao = st.columns([2.1, 1.3])

                with col_info:
                    st.markdown(f"#### #PED{pid:03d} — {item['cliente']}  |  Bairro: {item['bairro']}")
                    st.write(f"**Itens:** {item['itens_resumo']}")
                    st.caption(
                        f"Total: R$ {item['valor_total']:.2f} (Taxa: R$ {item['taxa_entrega']:.2f})  •  "
                        f"Pagamento: {item['forma_pagamento'].capitalize()}  •  {item['data_hora']}"
                    )

                with col_acao:
                    with st.form(f"form_concluir_entrega_{pid}", clear_on_submit=True):
                        codigo_digitado = st.text_input(
                            "Código do cliente (4 dígitos):",
                            max_chars=4,
                            placeholder="Ex: 4821",
                        )
                        confirmar = st.form_submit_button(
                            "✅ Validar e Concluir",
                            type="primary",
                            use_container_width=True,
                        )

                    if confirmar:
                        ok, res = concluir_entrega_com_codigo_motor(pid, codigo_digitado)
                        if ok:
                            if (
                                st.session_state.get("ultimo_codigo_delivery")
                                and st.session_state["ultimo_codigo_delivery"]["pedido_id"] == pid
                            ):
                                st.session_state["ultimo_codigo_delivery"] = None
                            notificar(f"Entrega #PED{pid:03d} concluída com sucesso!", "sucesso")
                            st.rerun()
                        else:
                            st.error(f"❌ {res}")

    st.divider()

    # 2. Pedidos em preparo (prontos para o delivery liberar e gerar código)
    st.markdown("### 📦 Aguardando Liberação do Delivery (Em Preparo)")
    if not aguardando_delivery:
        st.info("Nenhum pedido em preparo aguardando saída para entrega.")
    else:
        for item in aguardando_delivery:
            pid = item["id"]
            with st.container(border=True):
                col_info, col_acao = st.columns([2.2, 1.2])

                with col_info:
                    st.markdown(f"#### #PED{pid:03d} — {item['cliente']}  |  Bairro: {item['bairro']}")
                    st.write(f"**Itens:** {item['itens_resumo']}")
                    st.caption(
                        f"Total: R$ {item['valor_total']:.2f} (Taxa: R$ {item['taxa_entrega']:.2f})  •  "
                        f"Pagamento: {item['forma_pagamento'].capitalize()}  •  {item['data_hora']}"
                    )

                with col_acao:
                    if st.button(
                        "🚀 Liberar Saída (Gerar Código)",
                        key=f"liberar_deliv_{pid}",
                        type="primary",
                        use_container_width=True,
                    ):
                        ok, resultado = liberar_entrega_motor(pid)
                        if ok:
                            st.session_state["ultimo_codigo_delivery"] = {
                                "pedido_id": pid,
                                "codigo": resultado,
                            }
                            notificar(
                                f"Entrega #PED{pid:03d} liberada para saída! Código: {resultado}",
                                "sucesso",
                            )
                            st.rerun()
                        else:
                            st.error(f"❌ {resultado}")

    st.divider()

    # 3. Pedidos aprovados (ainda aguardando início na cozinha)
    st.markdown("### 👨‍🍳 Aguardando Início na Cozinha (Aprovado)")
    if not aguardando_cozinha:
        st.info("Nenhum pedido aguardando início na cozinha.")
    else:
        for item in aguardando_cozinha:
            pid = item["id"]
            with st.container(border=True):
                st.markdown(f"**#PED{pid:03d}** — {item['cliente']} | Bairro: **{item['bairro']}**")
                st.caption(
                    f"{item['itens_resumo']}  •  Total: R$ {item['valor_total']:.2f}  •  "
                    "Aguardando a cozinha iniciar o preparo."
                )


def _aba_historico_entregas():
    st.subheader("Histórico de Entregas e Taxas Arrecadadas")

    col_f1, col_f2 = st.columns([1.5, 1])
    with col_f1:
        filtro_bairro = st.text_input(
            "Filtrar histórico por bairro:",
            key="hist_deliv_bairro",
        ).strip()
    with col_f2:
        filtro_status = st.selectbox(
            "Status:",
            options=["todos", "concluido", "cancelado"],
            format_func=lambda s: {"todos": "Todos", "concluido": "Concluídas", "cancelado": "Canceladas"}[s],
            key="hist_deliv_status",
        )

    historico = [dict(e) for e in buscar_entregas(apenas_ativas=False, bairro=filtro_bairro)]

    if filtro_status != "todos":
        historico = [e for e in historico if e["status"] == filtro_status]

    if not historico:
        st.info("Nenhuma entrega encontrada para os filtros selecionados.")
        return

    concluidas = [e for e in historico if e["status"] == "concluido"]
    total_taxas = sum(e["taxa_entrega"] for e in concluidas)
    total_pedidos = sum(e["valor_total"] for e in concluidas)

    c1, c2, c3 = st.columns(3)
    c1.metric("Entregas Concluídas", len(concluidas))
    c2.metric("Total Arrecadado (Pedidos)", f"R$ {total_pedidos:.2f}")
    c3.metric("Total em Taxas de Entrega", f"R$ {total_taxas:.2f}")

    st.divider()

    tabela = [
        {
            "Pedido": f"#PED{e['id']:03d}",
            "Status": "✅ Concluída" if e["status"] == "concluido" else "❌ Cancelada",
            "Bairro": e["bairro"],
            "Cliente": e["cliente"],
            "Itens": e["itens_resumo"],
            "Taxa (R$)": f"R$ {e['taxa_entrega']:.2f}",
            "Total (R$)": f"R$ {e['valor_total']:.2f}",
            "Pagamento": e["forma_pagamento"].capitalize(),
            "Data/Hora": e["data_hora"],
        }
        for e in historico
    ]
    st.dataframe(tabela, use_container_width=True, hide_index=True)


def tela_delivery():
    st.title("🛵 Aba Delivery")
    exibir_notificacoes()

    aba1, aba2 = st.tabs([
        "🚦 Fila e Operação",
        "📜 Histórico e Taxas",
    ])

    with aba1:
        _aba_operacao_entregas()

    with aba2:
        _aba_historico_entregas()