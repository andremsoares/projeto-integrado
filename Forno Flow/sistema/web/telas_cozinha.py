import streamlit as st
import pandas as pd
from web.notificacoes import notificar, exibir_notificacoes
from web.telas_pedidos import secao_pedidos
from web.graficos import (
    grafico_pizza_status,
    grafico_barras,
    grafico_linha_area,
    agrupar_evolucao_diaria,
)
from setores.telas.estoque import (
    UNIDADES_VALIDAS,
    listar_estoque_motor,
    cadastrar_estoque_motor,
    editar_estoque_motor,
    registrar_compra_motor,
    registrar_perda_motor,
    desativar_ingrediente_motor,
    reativar_ingrediente_motor,
    listar_movimentacoes_motor,
    lista_reposicao_motor,
)
from setores.telas.receitas import (
    listar_produtos_ativos,
    cadastrar_receita_motor,
    obter_ficha_tecnica_motor,
    editar_item_receita_motor,
    alterar_preco_produto_motor,
    desativar_produto_motor,
)


def _secao_estoque():
    st.subheader("Gestão de Estoque e Insumos")

    sub = st.radio(
        "Sub-seção Estoque:",
        options=[
            "📋 Consultar Estoque",
            "🛒 Lista de Reposição",
            "📥 Compra / 🗑️ Perda",
            "➕ Cadastrar / ✏️ Editar",
            "📜 Extrato de Movimentações",
        ],
        horizontal=True,
        key="nav_cozinha_estoque",
        label_visibility="collapsed",
    )
    st.divider()

    if sub == "📋 Consultar Estoque":
        col_f1, col_f2 = st.columns([1.5, 1])
        with col_f1:
            filtro_nome = st.text_input("Buscar ingrediente por nome:", key="est_busca_nome")
        mostrar_inativos = st.checkbox("Mostrar ingredientes desativados", key="est_mostrar_inativos")

        opcoes_status = [
            "",
            "Fora de estoque",
            "Estoque crítico",
            "Estoque baixo",
            "Estoque médio",
            "Estoque ideal",
        ]
        if mostrar_inativos:
            opcoes_status.append("Desativado")

        with col_f2:
            filtro_status = st.selectbox(
                "Filtrar por status:",
                options=opcoes_status,
                format_func=lambda s: "Todos os status" if s == "" else s,
                key="est_busca_status",
            )

        itens = listar_estoque_motor(
            nome=filtro_nome,
            prioridade=filtro_status,
            incluir_inativos=mostrar_inativos,
        )
        if not itens:
            st.info("Nenhum ingrediente encontrado.")
        else:
            col_pizza, col_tab = st.columns([1, 1.8])

            with col_pizza:
                st.markdown("#### Status do Estoque (%)")
                df_st_est = (
                    pd.Series([i["status"] for i in itens])
                    .value_counts()
                    .reset_index()
                )
                df_st_est.columns = ["Status", "Quantidade"]
                fig_est = grafico_pizza_status(df_st_est, "Status", "Quantidade", altura=320)
                st.plotly_chart(fig_est, use_container_width=True, key="coz_pizza_estoque")

            with col_tab:
                st.markdown("#### Lista de Insumos")
                tabela = [
                    {
                        "Código": i["codigo"],
                        "Ingrediente": i["ingrediente"].capitalize(),
                        "Saldo Atual": f"{i['quantidade']:g} {i['unidade']}",
                        "Mínimo": f"{i['estoque_minimo']:g} {i['unidade']}",
                        "Ideal": f"{i['estoque_ideal']:g} {i['unidade']}",
                        "Custo Unit.": f"R$ {i['custo_unitario']:.2f}",
                        "Situação": "Ativo" if i["ativo"] == 1 else "Desativado",
                        "Status": i["status"],
                    }
                    for i in itens
                ]
                st.dataframe(tabela, use_container_width=True, hide_index=True)

    elif sub == "🛒 Lista de Reposição":
        apenas_urgentes = st.checkbox("Mostrar apenas itens urgentes (Crítico ou Fora de estoque)", key="est_urgentes")
        reposicao = lista_reposicao_motor(apenas_urgentes=apenas_urgentes)

        if not reposicao:
            st.success("Nenhum ingrediente precisando de reposição no momento!")
        else:
            orcamento_total = sum(r["custo_estimado"] for r in reposicao)
            c1, c2 = st.columns(2)
            c1.metric("Itens para Compra", len(reposicao))
            c2.metric("Orçamento Estimado", f"R$ {orcamento_total:.2f}")

            tabela_rep = [
                {
                    "Código": r["codigo"],
                    "Ingrediente": r["ingrediente"].capitalize(),
                    "Atual": f"{r['quantidade']:g} {r['unidade']}",
                    "Ideal": f"{r['estoque_ideal']:g} {r['unidade']}",
                    "Comprar": f"{r['quantidade_repor']:g} {r['unidade']}",
                    "Status": r["status"],
                    "Custo Est. (R$)": f"R$ {r['custo_estimado']:.2f}",
                }
                for r in reposicao
            ]
            st.dataframe(tabela_rep, use_container_width=True, hide_index=True)

    elif sub == "📥 Compra / 🗑️ Perda":
        itens_ativos = listar_estoque_motor()
        if not itens_ativos:
            st.warning("Cadastre ao menos um ingrediente antes de registrar movimentações.")
        else:
            mapa_itens = {i["id"]: i for i in itens_ativos}
            col_compra, col_perda = st.columns(2)

            with col_compra:
                st.markdown("#### 📥 Registrar Compra / Reposição")
                id_compra = st.selectbox(
                    "Ingrediente comprado:",
                    options=list(mapa_itens.keys()),
                    format_func=lambda idx: f"{mapa_itens[idx]['ingrediente']} (Atual: {mapa_itens[idx]['quantidade']:g} {mapa_itens[idx]['unidade']})",
                    key="sel_compra_ing",
                )
                ing_c = mapa_itens[id_compra]

                with st.form("form_compra_estoque", clear_on_submit=True):
                    qtd_comp = st.number_input(
                        f"Quantidade comprada ({ing_c['unidade']}):",
                        min_value=0.01,
                        step=1.0,
                    )
                    custo_comp = st.number_input(
                        "Custo unitário (R$):",
                        min_value=0.0,
                        value=float(ing_c["custo_unitario"]),
                        step=0.10,
                    )
                    enviar_compra = st.form_submit_button("Registrar Compra", type="primary", use_container_width=True)

                if enviar_compra:
                    ok, msg = registrar_compra_motor(id_compra, qtd_comp, custo_comp)
                    if ok:
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

            with col_perda:
                st.markdown("#### 🗑️ Registrar Perda / Desperdício")
                id_perda = st.selectbox(
                    "Ingrediente perdido:",
                    options=list(mapa_itens.keys()),
                    format_func=lambda idx: f"{mapa_itens[idx]['ingrediente']} (Saldo: {mapa_itens[idx]['quantidade']:g} {mapa_itens[idx]['unidade']})",
                    key="sel_perda_ing",
                )
                ing_p = mapa_itens[id_perda]

                with st.form("form_perda_estoque", clear_on_submit=True):
                    qtd_perd = st.number_input(
                        f"Quantidade descartada ({ing_p['unidade']}):",
                        min_value=0.01,
                        step=1.0,
                    )
                    enviar_perda = st.form_submit_button("Registrar Perda", use_container_width=True)

                if enviar_perda:
                    ok, msg = registrar_perda_motor(id_perda, qtd_perd)
                    if ok:
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

    elif sub == "➕ Cadastrar / ✏️ Editar":
        col_cad, col_edit = st.columns(2)

        with col_cad:
            st.markdown("#### ➕ Cadastrar Novo Ingrediente")
            with st.form("form_cad_estoque", clear_on_submit=True):
                nome_novo = st.text_input("Nome do ingrediente:")
                unidade_nova = st.selectbox("Unidade de medida:", options=list(UNIDADES_VALIDAS))
                qtd_inicial = st.number_input("Quantidade inicial:", min_value=0.0, step=1.0)
                custo_novo = st.number_input("Custo unitário (R$):", min_value=0.0, step=0.10)
                min_novo = st.number_input("Estoque mínimo:", min_value=0.0, step=1.0)
                ideal_novo = st.number_input("Estoque ideal:", min_value=0.1, value=10.0, step=1.0)
                salvar_novo = st.form_submit_button("Cadastrar Ingrediente", type="primary", use_container_width=True)

            if salvar_novo:
                ok, msg = cadastrar_estoque_motor(
                    nome_novo, unidade_nova, qtd_inicial, custo_novo, min_novo, ideal_novo
                )
                if ok:
                    notificar(msg, "sucesso")
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")

        with col_edit:
            st.markdown("#### ✏️ Editar ou Desativar Existente")
            itens_ativos = listar_estoque_motor()
            if not itens_ativos:
                st.info("Nenhum ingrediente ativo para editar.")
            else:
                mapa_edit = {i["id"]: i for i in itens_ativos}
                id_edit = st.selectbox(
                    "Selecione o ingrediente:",
                    options=list(mapa_edit.keys()),
                    format_func=lambda idx: f"{mapa_edit[idx]['codigo']} - {mapa_edit[idx]['ingrediente']}",
                    key="sel_edit_ing",
                )
                reg = mapa_edit[id_edit]

                with st.form("form_edit_estoque"):
                    ed_nome = st.text_input("Nome:", value=reg["ingrediente"])
                    ed_un = st.selectbox(
                        "Unidade:",
                        options=list(UNIDADES_VALIDAS),
                        index=list(UNIDADES_VALIDAS).index(reg["unidade"]),
                    )
                    ed_qtd = st.number_input("Saldo atual:", min_value=0.0, value=float(reg["quantidade"]), step=1.0)
                    ed_custo = st.number_input("Custo unitário (R$):", min_value=0.0, value=float(reg["custo_unitario"]), step=0.10)
                    ed_min = st.number_input("Estoque mínimo:", min_value=0.0, value=float(reg["estoque_minimo"]), step=1.0)
                    ed_ideal = st.number_input("Estoque ideal:", min_value=0.1, value=float(reg["estoque_ideal"]), step=1.0)
                    salvar_ed = st.form_submit_button("Salvar Alterações", type="primary", use_container_width=True)

                if salvar_ed:
                    ok, msg = editar_estoque_motor(
                        id_edit, ed_nome, ed_un, ed_qtd, ed_custo, ed_min, ed_ideal
                    )
                    if ok:
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

                if st.button(f"🚫 Desativar '{reg['ingrediente']}'", key=f"btn_desat_ing_{id_edit}", use_container_width=True):
                    ok, msg = desativar_ingrediente_motor(id_edit)
                    if ok:
                        notificar(msg, "aviso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

            st.divider()
            st.markdown("#### ♻️ Reativar Ingrediente Desativado")
            itens_inativos = listar_estoque_motor(apenas_inativos=True)
            if not itens_inativos:
                st.caption("Nenhum ingrediente desativado no momento.")
            else:
                mapa_inat = {i["id"]: i for i in itens_inativos}
                id_reat = st.selectbox(
                    "Selecione o ingrediente desativado:",
                    options=list(mapa_inat.keys()),
                    format_func=lambda idx: f"{mapa_inat[idx]['codigo']} - {mapa_inat[idx]['ingrediente']} (Saldo: {mapa_inat[idx]['quantidade']:g} {mapa_inat[idx]['unidade']})",
                    key="sel_reativar_ing",
                )
                reg_inat = mapa_inat[id_reat]

                if st.button(
                    f"♻️ Reativar '{reg_inat['ingrediente']}'",
                    key=f"btn_reat_ing_{id_reat}",
                    type="primary",
                    use_container_width=True,
                ):
                    ok, msg = reativar_ingrediente_motor(id_reat)
                    if ok:
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

    elif sub == "📜 Extrato de Movimentações":
        tipo_filtro = st.selectbox(
            "Filtrar por tipo de movimentação:",
            options=["", "entrada", "saida_venda", "perda", "ajuste", "estorno"],
            format_func=lambda t: "Todas" if t == "" else t,
            key="mov_filtro_tipo",
        )
        movs = listar_movimentacoes_motor(tipo=tipo_filtro)
        if not movs:
            st.info("Nenhuma movimentação encontrada.")
        else:
            nomes_tipos = {
                "entrada": "Entrada (Compra)",
                "saida_venda": "Saída (Venda)",
                "perda": "Perda",
                "ajuste": "Ajuste",
                "estorno": "Estorno",
            }
            movs_dicts = [dict(m) for m in movs]

            col_bar_m, col_area_m = st.columns(2)
            with col_bar_m:
                st.markdown("#### Valor Movimentado por Tipo (R$)")
                df_tipo = pd.DataFrame([
                    {"Tipo": nomes_tipos.get(m["tipo"], m["tipo"]), "Valor": float(m["custo_total"])}
                    for m in movs_dicts
                ])
                df_tipo = df_tipo.groupby("Tipo", as_index=False)["Valor"].sum()
                fig_m_bar = grafico_barras(
                    df_tipo,
                    col_x="Tipo",
                    col_y="Valor",
                    cores=["#10B981", "#3B82F6", "#EF4444", "#F59E0B", "#8B5CF6"],
                    prefixo_y="R$ ",
                    titulo_y="Valor (R$)",
                    altura=300,
                )
                st.plotly_chart(fig_m_bar, use_container_width=True, key="coz_bar_mov")

            with col_area_m:
                st.markdown("#### Evolução Diária de Movimentações (R$)")
                df_evol_mov = agrupar_evolucao_diaria(movs_dicts, col_data="data_hora", col_valor="custo_total")
                if not df_evol_mov.empty:
                    fig_m_area = grafico_linha_area(
                        df_evol_mov,
                        col_x="Data",
                        col_y="Valor",
                        cor_linha="#F59E0B",
                        cor_area="rgba(245, 158, 11, 0.20)",
                        prefixo_y="R$ ",
                        titulo_y="Valor (R$)",
                        altura=300,
                    )
                    st.plotly_chart(fig_m_area, use_container_width=True, key="coz_area_mov")

            st.divider()

            tabela_mov = [
                {
                    "Código": m["codigo"],
                    "Data/Hora": m["data_hora"],
                    "Ingrediente": m["ingrediente"].capitalize(),
                    "Tipo": nomes_tipos.get(m["tipo"], m["tipo"]),
                    "Quantidade": f"{m['quantidade']:g} {m['unidade']}",
                    "Valor Total": f"R$ {m['custo_total']:.2f}",
                }
                for m in movs_dicts
            ]
            st.dataframe(tabela_mov, use_container_width=True, hide_index=True)


def _secao_receitas():
    st.subheader("Cardápio e Fichas Técnicas")

    sub = st.radio(
        "Sub-seção Receitas:",
        options=[
            "🍕 Cardápio e Rentabilidade",
            "📄 Consultar Ficha Técnica",
            "➕ Cadastrar Produto / Receita",
            "✏️ Editar Receita / Preço",
        ],
        horizontal=True,
        key="nav_cozinha_receitas",
        label_visibility="collapsed",
    )
    st.divider()

    if sub == "🍕 Cardápio e Rentabilidade":
        cardapio = listar_produtos_ativos()
        if not cardapio:
            st.info("Nenhum produto ativo cadastrado no cardápio.")
        else:
            df_card = pd.DataFrame([
                {
                    "Produto": p["nome"],
                    "Venda (R$)": float(p["preco"]),
                    "Custo (R$)": float(p["custo"]),
                    "Lucro (R$)": float(p["lucro"]),
                }
                for p in cardapio
            ])
            st.markdown("#### Preço, Custo e Lucro Unitário por Produto")
            fig_card = grafico_barras(
                df_card,
                col_x="Produto",
                col_y=["Venda (R$)", "Custo (R$)", "Lucro (R$)"],
                cores=["#3B82F6", "#F59E0B", "#10B981"],
                prefixo_y="R$ ",
                titulo_y="Valor (R$)",
                altura=320,
                agrupado=True,
            )
            st.plotly_chart(fig_card, use_container_width=True, key="coz_bar_cardapio")

            tabela = [
                {
                    "ID": p["id"],
                    "Produto": p["nome"],
                    "Categoria": p["categoria"],
                    "Venda (R$)": f"R$ {p['preco']:.2f}",
                    "Custo (R$)": f"R$ {p['custo']:.2f}",
                    "Lucro Unit.": f"R$ {p['lucro']:.2f}",
                    "Margem": f"{p['margem_pct']:.1f}%",
                    "Disponível Hoje": f"{p['disponivel']} un" if p["disponivel"] > 0 else "ESGOTADO",
                }
                for p in cardapio
            ]
            st.dataframe(tabela, use_container_width=True, hide_index=True)

    elif sub == "📄 Consultar Ficha Técnica":
        cardapio = listar_produtos_ativos()
        if not cardapio:
            st.info("Nenhum produto ativo cadastrado.")
        else:
            mapa_prod = {p["id"]: p for p in cardapio}
            prod_id = st.selectbox(
                "Selecione o produto:",
                options=list(mapa_prod.keys()),
                format_func=lambda idx: f"{mapa_prod[idx]['nome']} ({mapa_prod[idx]['categoria']})",
                key="ft_prod_sel",
            )
            ficha = obter_ficha_tecnica_motor(prod_id)
            if ficha:
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("Preço de Venda", f"R$ {ficha['preco']:.2f}")
                c2.metric("Custo de Produção", f"R$ {ficha['custo_total']:.2f}")
                c3.metric("Lucro Unitário", f"R$ {ficha['lucro']:.2f}", delta=f"{ficha['margem_pct']:.1f}%")
                c4.metric("Capacidade Atual", f"{ficha['capacidade']} un")

                tabela_ft = [
                    {
                        "Ingrediente": it["ingrediente"].capitalize(),
                        "Qtd por Unidade": f"{it['quantidade_necessaria']:g} {it['unidade']}",
                        "Custo na Receita": f"R$ {it['custo_item']:.2f}",
                        "Saldo em Estoque": f"{it['saldo_atual']:g} {it['unidade']}",
                        "Rendimento": f"{it['rendimento']} un" if it["ingrediente_ativo"] == 1 else "DESATIVADO",
                    }
                    for it in ficha["itens"]
                ]
                st.dataframe(tabela_ft, use_container_width=True, hide_index=True)

    elif sub == "➕ Cadastrar Produto / Receita":
        insumos = listar_estoque_motor()
        if not insumos:
            st.warning("Cadastre ingredientes no estoque antes de criar uma receita.")
        else:
            if "nova_receita_itens" not in st.session_state:
                st.session_state["nova_receita_itens"] = {}

            mapa_ins = {i["id"]: i for i in insumos}

            col_montagem, col_dados = st.columns([1.1, 1])

            with col_montagem:
                st.markdown("#### 1. Montar Ingredientes da Receita")
                c_ing, c_qtd = st.columns([1.4, 1])
                with c_ing:
                    ing_sel = st.selectbox(
                        "Ingrediente:",
                        options=list(mapa_ins.keys()),
                        format_func=lambda idx: f"{mapa_ins[idx]['ingrediente']} ({mapa_ins[idx]['unidade']})",
                        key="rec_add_ing",
                    )
                with c_qtd:
                    qtd_sel = st.number_input(
                        f"Qtd ({mapa_ins[ing_sel]['unidade']}):",
                        min_value=0.01,
                        step=1.0,
                        key="rec_add_qtd",
                    )

                b1, b2 = st.columns(2)
                if b1.button("➕ Adicionar à Receita", use_container_width=True):
                    st.session_state["nova_receita_itens"][ing_sel] = qtd_sel
                    notificar(
                        f"Ingrediente '{mapa_ins[ing_sel]['ingrediente'].capitalize()}' adicionado à receita.",
                        "sucesso",
                    )
                    st.rerun()
                if b2.button("🗑️ Limpar Lista", use_container_width=True):
                    st.session_state["nova_receita_itens"] = {}
                    notificar("Lista de ingredientes da receita limpa.", "aviso")
                    st.rerun()

                itens_atuais = st.session_state["nova_receita_itens"]
                custo_estimado = 0.0
                if itens_atuais:
                    preview = []
                    for iid, qtd in itens_atuais.items():
                        if iid in mapa_ins:
                            info = mapa_ins[iid]
                            c_item = round(qtd * info["custo_unitario"], 2)
                            custo_estimado += c_item
                            preview.append({
                                "Ingrediente": info["ingrediente"].capitalize(),
                                "Qtd": f"{qtd:g} {info['unidade']}",
                                "Custo (R$)": f"R$ {c_item:.2f}",
                            })
                    st.dataframe(preview, use_container_width=True, hide_index=True)
                    st.info(f"Custo estimado de produção: **R$ {custo_estimado:.2f}**")
                else:
                    st.caption("Nenhum ingrediente adicionado ainda.")

            with col_dados:
                st.markdown("#### 2. Dados do Produto")
                with st.form("form_salvar_receita", clear_on_submit=True):
                    nome_prod = st.text_input("Nome do produto (ex: Pizza Calabresa):")
                    cat_prod = st.text_input("Categoria (ex: Pizza, Bebida):")
                    preco_prod = st.number_input("Preço de venda (R$):", min_value=0.0, step=1.0)
                    salvar_rec = st.form_submit_button("💾 Salvar Produto e Receita", type="primary", use_container_width=True)

                if salvar_rec:
                    lista_tuplas = list(st.session_state["nova_receita_itens"].items())
                    ok, msg = cadastrar_receita_motor(nome_prod, cat_prod, preco_prod, lista_tuplas)
                    if ok:
                        st.session_state["nova_receita_itens"] = {}
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

    elif sub == "✏️ Editar Receita / Preço":
        cardapio = listar_produtos_ativos()
        if not cardapio:
            st.info("Nenhum produto ativo disponível.")
        else:
            mapa_prod = {p["id"]: p for p in cardapio}
            prod_id = st.selectbox(
                "Selecione o produto para editar:",
                options=list(mapa_prod.keys()),
                format_func=lambda idx: f"{mapa_prod[idx]['nome']} — R$ {mapa_prod[idx]['preco']:.2f}",
                key="edit_rec_prod",
            )
            ficha = obter_ficha_tecnica_motor(prod_id)

            col_ing_ed, col_preco_ed = st.columns([1.2, 1])

            with col_ing_ed:
                st.markdown("#### Ingredientes da Ficha Técnica")
                if ficha and ficha["itens"]:
                    for it in ficha["itens"]:
                        c_nome, c_val, c_btn1, c_btn2 = st.columns([1.5, 1, 0.7, 0.7])
                        c_nome.write(f"**{it['ingrediente'].capitalize()}** ({it['unidade']})")
                        nova_q = c_val.number_input(
                            "Qtd",
                            min_value=0.01,
                            value=float(it["quantidade_necessaria"]),
                            step=1.0,
                            label_visibility="collapsed",
                            key=f"q_ed_{prod_id}_{it['ingrediente_id']}",
                        )
                        if c_btn1.button("💾", key=f"save_ed_{prod_id}_{it['ingrediente_id']}", help="Salvar quantidade"):
                            ok, msg = editar_item_receita_motor(prod_id, "alterar", it["ingrediente_id"], nova_q)
                            if ok:
                                notificar(msg, "sucesso")
                                st.rerun()
                            else:
                                st.error(f"❌ {msg}")
                        if c_btn2.button("🗑️", key=f"del_ed_{prod_id}_{it['ingrediente_id']}", help="Remover ingrediente"):
                            ok, msg = editar_item_receita_motor(prod_id, "remover", it["ingrediente_id"])
                            if ok:
                                notificar(msg, "aviso")
                                st.rerun()
                            else:
                                st.error(f"❌ {msg}")

                st.divider()
                st.markdown("#### Adicionar Novo Ingrediente à Receita")
                insumos_todos = listar_estoque_motor()
                ids_na_rec = {it["ingrediente_id"] for it in ficha["itens"]} if ficha else set()
                disponiveis = [i for i in insumos_todos if i["id"] not in ids_na_rec]

                if disponiveis:
                    mapa_disp = {i["id"]: i for i in disponiveis}
                    with st.form(f"form_add_ing_rec_{prod_id}", clear_on_submit=True):
                        novo_ing_id = st.selectbox(
                            "Ingrediente:",
                            options=list(mapa_disp.keys()),
                            format_func=lambda idx: f"{mapa_disp[idx]['ingrediente']} ({mapa_disp[idx]['unidade']})",
                        )
                        qtd_add = st.number_input("Quantidade por unidade:", min_value=0.01, step=1.0)
                        add_btn = st.form_submit_button("Adicionar Ingrediente", use_container_width=True)

                    if add_btn:
                        ok, msg = editar_item_receita_motor(prod_id, "adicionar", novo_ing_id, qtd_add)
                        if ok:
                            notificar(msg, "sucesso")
                            st.rerun()
                        else:
                            st.error(f"❌ {msg}")
                else:
                    st.caption("Todos os insumos ativos já estão nesta receita.")

            with col_preco_ed:
                st.markdown("#### Preço de Venda e Status")
                with st.form(f"form_preco_{prod_id}"):
                    novo_preco = st.number_input(
                        "Novo preço de venda (R$):",
                        min_value=0.0,
                        value=float(ficha["preco"]),
                        step=1.0,
                    )
                    salvar_preco = st.form_submit_button("Atualizar Preço", type="primary", use_container_width=True)

                if salvar_preco:
                    ok, msg = alterar_preco_produto_motor(prod_id, novo_preco)
                    if ok:
                        notificar(msg, "sucesso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")

                st.divider()
                if st.button(f"🚫 Desativar '{ficha['nome']}' do Cardápio", key=f"desat_prod_{prod_id}", use_container_width=True):
                    ok, msg = desativar_produto_motor(prod_id)
                    if ok:
                        notificar(msg, "aviso")
                        st.rerun()
                    else:
                        st.error(f"❌ {msg}")


def tela_cozinha():
    st.title("👨‍🍳 Aba Cozinha")
    exibir_notificacoes()

    aba = st.radio(
        "Seção da Cozinha:",
        options=["📋 Pedidos", "📦 Estoque", "📖 Receitas e Cardápio"],
        horizontal=True,
        key="nav_cozinha_principal",
        label_visibility="collapsed",
    )
    st.divider()

    if aba == "📋 Pedidos":
        secao_pedidos()
    elif aba == "📦 Estoque":
        _secao_estoque()
    elif aba == "📖 Receitas e Cardápio":
        _secao_receitas()