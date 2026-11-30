import sqlite3
from datetime import datetime
from banco import conectar


# auxiliar interno: monta filtro de período ('hoje', 'mes' ou 'tudo')

def _montar_filtro_periodo(periodo="tudo", coluna="data_hora"):
    periodo_limpo = periodo.strip().lower()
    agora = datetime.now()

    if periodo_limpo == "hoje":
        return f" AND {coluna} LIKE ?", [f"{agora.strftime('%Y-%m-%d')}%"]
    elif periodo_limpo == "mes":
        return f" AND {coluna} LIKE ?", [f"{agora.strftime('%Y-%m')}%"]
    elif periodo_limpo == "tudo":
        return "", []
    else:
        raise ValueError("Período inválido. Use 'hoje', 'mes' ou 'tudo'.")


# motor 1: resumo geral / fechamento de caixa (apenas pedidos concluídos)

def resumo_financeiro_motor(periodo="tudo"):
    filtro_sql, params = _montar_filtro_periodo(periodo, coluna="data_hora")
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(f"""
            SELECT COUNT(*) AS qtd_pedidos,
                   COALESCE(SUM(valor_total), 0) AS faturamento_bruto,
                   COALESCE(SUM(taxa_entrega), 0) AS total_taxas_entrega,
                   COALESCE(SUM(custo_total), 0) AS custo_producao
            FROM pedidos
            WHERE status = 'concluido'
            {filtro_sql}
        """, params)
        dados = cursor.fetchone()

        qtd_pedidos = dados["qtd_pedidos"]
        faturamento_bruto = round(dados["faturamento_bruto"], 2)
        total_taxas = round(dados["total_taxas_entrega"], 2)
        custo_producao = round(dados["custo_producao"], 2)

        # Receita de produtos desconta a taxa de entrega (repasse de frete)
        receita_produtos = round(faturamento_bruto - total_taxas, 2)
        lucro_bruto = round(receita_produtos - custo_producao, 2)

        margem_lucro = (
            round((lucro_bruto / receita_produtos) * 100, 2)
            if receita_produtos > 0
            else 0.0
        )
        ticket_medio = (
            round(faturamento_bruto / qtd_pedidos, 2)
            if qtd_pedidos > 0
            else 0.0
        )

        # Perdas de estoque no mesmo período para estimar resultado operacional
        cursor.execute(f"""
            SELECT COALESCE(SUM(custo_total), 0) AS total_perdas
            FROM movimentacoes_estoque
            WHERE tipo = 'perda'
            {filtro_sql}
        """, params)
        total_perdas = round(cursor.fetchone()["total_perdas"], 2)
        resultado_operacional = round(lucro_bruto - total_perdas, 2)

        return {
            "periodo": periodo,
            "qtd_pedidos": qtd_pedidos,
            "faturamento_bruto": faturamento_bruto,
            "total_taxas_entrega": total_taxas,
            "receita_produtos": receita_produtos,
            "custo_producao": custo_producao,
            "lucro_bruto": lucro_bruto,
            "margem_lucro_pct": margem_lucro,
            "ticket_medio": ticket_medio,
            "perdas_estoque": total_perdas,
            "resultado_operacional": resultado_operacional,
        }
    finally:
        conexao.close()


# motor 2: faturamento agrupado por forma de pagamento

def faturamento_pagamento_motor(periodo="tudo"):
    filtro_sql, params = _montar_filtro_periodo(periodo, coluna="data_hora")
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(f"""
            SELECT forma_pagamento,
                   COUNT(*) AS qtd_pedidos,
                   COALESCE(SUM(valor_total), 0) AS total_recebido
            FROM pedidos
            WHERE status = 'concluido'
            {filtro_sql}
            GROUP BY forma_pagamento
            ORDER BY total_recebido DESC
        """, params)
        linhas = cursor.fetchall()

        total_geral = sum(l["total_recebido"] for l in linhas)
        resultado = []

        for l in linhas:
            valor = round(l["total_recebido"], 2)
            percentual = (
                round((valor / total_geral) * 100, 2)
                if total_geral > 0
                else 0.0
            )
            resultado.append({
                "forma_pagamento": l["forma_pagamento"],
                "qtd_pedidos": l["qtd_pedidos"],
                "total_recebido": valor,
                "percentual": percentual,
            })

        return resultado
    finally:
        conexao.close()


# motor 3: ranking de rentabilidade por produto

def rentabilidade_produtos_motor(periodo="tudo"):
    filtro_sql, params = _montar_filtro_periodo(periodo, coluna="p.data_hora")
    conexao = conectar()
    try:
        cursor = conexao.cursor()
        cursor.execute(f"""
            SELECT pr.id AS produto_id,
                   pr.nome,
                   pr.categoria,
                   COALESCE(SUM(ip.quantidade), 0) AS qtd_vendida,
                   COALESCE(SUM(ip.quantidade * ip.preco_unitario), 0) AS receita_total,
                   COALESCE(SUM(ip.quantidade * ip.custo_unitario), 0) AS custo_total
            FROM itens_pedido ip
            INNER JOIN pedidos p ON ip.pedido_id = p.id
            INNER JOIN produtos pr ON ip.produto_id = pr.id
            WHERE p.status = 'concluido'
            {filtro_sql}
            GROUP BY pr.id, pr.nome, pr.categoria
            ORDER BY (receita_total - custo_total) DESC
        """, params)
        linhas = cursor.fetchall()

        ranking = []
        for l in linhas:
            receita = round(l["receita_total"], 2)
            custo = round(l["custo_total"], 2)
            lucro = round(receita - custo, 2)
            margem = round((lucro / receita) * 100, 2) if receita > 0 else 0.0

            ranking.append({
                "produto_id": l["produto_id"],
                "nome": l["nome"],
                "categoria": l["categoria"],
                "qtd_vendida": l["qtd_vendida"],
                "receita_total": receita,
                "custo_total": custo,
                "lucro_total": lucro,
                "margem_pct": margem,
            })

        return ranking
    finally:
        conexao.close()


# motor 4: custos de compras, perdas e capital parado no estoque

def custos_estoque_motor(periodo="tudo"):
    filtro_sql, params = _montar_filtro_periodo(periodo, coluna="data_hora")
    conexao = conectar()
    try:
        cursor = conexao.cursor()

        # Movimentações do período por tipo
        cursor.execute(f"""
            SELECT tipo,
                   COUNT(*) AS qtd_movimentacoes,
                   COALESCE(SUM(custo_total), 0) AS total_custo
            FROM movimentacoes_estoque
            WHERE 1 = 1
            {filtro_sql}
            GROUP BY tipo
        """, params)
        movs = {row["tipo"]: row for row in cursor.fetchall()}

        # Valor imobilizado atualmente no estoque ativo
        cursor.execute("""
            SELECT COALESCE(SUM(quantidade * custo_unitario), 0) AS valor_estoque,
                   COUNT(*) AS total_insumos_ativos,
                   COALESCE(SUM(CASE WHEN quantidade <= estoque_minimo THEN 1 ELSE 0 END), 0) AS insumos_criticos
            FROM estoque
            WHERE ativo = 1
        """)
        est = cursor.fetchone()

        def _pegar_custo(tipo):
            return round(movs[tipo]["total_custo"], 2) if tipo in movs else 0.0

        def _pegar_qtd(tipo):
            return movs[tipo]["qtd_movimentacoes"] if tipo in movs else 0

        return {
            "periodo": periodo,
            "total_compras": _pegar_custo("entrada"),
            "qtd_compras": _pegar_qtd("entrada"),
            "total_saida_vendas": _pegar_custo("saida_venda"),
            "total_perdas": _pegar_custo("perda"),
            "qtd_perdas": _pegar_qtd("perda"),
            "total_estornos": _pegar_custo("estorno"),
            "valor_estoque_atual": round(est["valor_estoque"], 2),
            "total_insumos_ativos": est["total_insumos_ativos"],
            "insumos_criticos": est["insumos_criticos"],
        }
    finally:
        conexao.close()


# motor 5: relatório de entregas vs retiradas, taxas por bairro e cancelamentos

def entregas_cancelamentos_motor(periodo="tudo"):
    filtro_sql, params = _montar_filtro_periodo(periodo, coluna="data_hora")
    conexao = conectar()
    try:
        cursor = conexao.cursor()

        # Comparativo entrega x retirada (concluídos)
        cursor.execute(f"""
            SELECT tipo_entrega,
                   COUNT(*) AS qtd_pedidos,
                   COALESCE(SUM(valor_total), 0) AS total_faturado,
                   COALESCE(SUM(taxa_entrega), 0) AS total_taxas
            FROM pedidos
            WHERE status = 'concluido'
            {filtro_sql}
            GROUP BY tipo_entrega
        """, params)
        por_tipo = {row["tipo_entrega"]: row for row in cursor.fetchall()}

        # Entregas e taxas agrupadas por bairro (concluídas)
        cursor.execute(f"""
            SELECT COALESCE(bairro, 'Não informado') AS bairro,
                   COUNT(*) AS qtd_entregas,
                   COALESCE(SUM(taxa_entrega), 0) AS total_taxas
            FROM pedidos
            WHERE status = 'concluido'
              AND tipo_entrega = 'entrega'
            {filtro_sql}
            GROUP BY COALESCE(bairro, 'Não informado')
            ORDER BY qtd_entregas DESC, total_taxas DESC
        """, params)
        bairros = [
            {
                "bairro": r["bairro"],
                "qtd_entregas": r["qtd_entregas"],
                "total_taxas": round(r["total_taxas"], 2),
            }
            for r in cursor.fetchall()
        ]

        # Impacto de pedidos cancelados no período
        cursor.execute(f"""
            SELECT COUNT(*) AS qtd_cancelados,
                   COALESCE(SUM(valor_total), 0) AS valor_cancelado
            FROM pedidos
            WHERE status = 'cancelado'
            {filtro_sql}
        """, params)
        canc = cursor.fetchone()

        def _dados_tipo(chave):
            if chave not in por_tipo:
                return {"qtd_pedidos": 0, "total_faturado": 0.0, "total_taxas": 0.0}
            r = por_tipo[chave]
            return {
                "qtd_pedidos": r["qtd_pedidos"],
                "total_faturado": round(r["total_faturado"], 2),
                "total_taxas": round(r["total_taxas"], 2),
            }

        return {
            "periodo": periodo,
            "entrega": _dados_tipo("entrega"),
            "retirada": _dados_tipo("retirada"),
            "bairros": bairros,
            "qtd_cancelados": canc["qtd_cancelados"],
            "valor_cancelado": round(canc["valor_cancelado"], 2),
        }
    finally:
        conexao.close()


def escolher_periodo():
    print("\nSelecione o período do relatório:")
    print("1 - Hoje")
    print("2 - Este mês")
    print("3 - Todo o período")
    print("0 - Voltar")

    opcao = input("Escolha uma opção: ").strip()

    if opcao == "0":
        return None, None

    mapa_periodos = {
        "1": ("hoje", "HOJE"),
        "2": ("mes", "ESTE MÊS"),
        "3": ("tudo", "TODO O PERÍODO")
    }

    if opcao not in mapa_periodos:
        print("Opção inválida.")
        return None, None

    return mapa_periodos[opcao]


# tela 1: resumo geral / fechamento de caixa

def exibir_resumo_financeiro():
    periodo, titulo = escolher_periodo()
    if not periodo:
        return

    try:
        dados = resumo_financeiro_motor(periodo)
    except (ValueError, sqlite3.Error) as erro:
        print(f"Erro ao gerar resumo financeiro: {erro}")
        return

    print(f"\n========== RESUMO FINANCEIRO ({titulo}) ==========")
    print(f"Pedidos concluídos:          {dados['qtd_pedidos']}")
    print(f"Ticket médio:                R$ {dados['ticket_medio']:.2f}")
    print("-" * 52)
    print(f"Faturamento bruto:           R$ {dados['faturamento_bruto']:.2f}")
    print(f"(-) Taxas de entrega:        R$ {dados['total_taxas_entrega']:.2f}")
    print(f"(=) Receita de produtos:     R$ {dados['receita_produtos']:.2f}")
    print(f"(-) Custo de produção (CMV): R$ {dados['custo_producao']:.2f}")
    print("-" * 52)
    print(f"(=) Lucro bruto:             R$ {dados['lucro_bruto']:.2f} ({dados['margem_lucro_pct']:.1f}%)")
    print(f"(-) Perdas de estoque:       R$ {dados['perdas_estoque']:.2f}")
    print("=" * 52)
    print(f"(=) Resultado operacional:   R$ {dados['resultado_operacional']:.2f}")


# tela 2: faturamento por forma de pagamento

def exibir_faturamento_pagamento():
    periodo, titulo = escolher_periodo()
    if not periodo:
        return

    try:
        dados = faturamento_pagamento_motor(periodo)
    except (ValueError, sqlite3.Error) as erro:
        print(f"Erro ao gerar faturamento por pagamento: {erro}")
        return

    print(f"\n========== FATURAMENTO POR PAGAMENTO ({titulo}) ==========")

    if not dados:
        print("Nenhum pedido concluído encontrado para este período.")
        return

    print("+--------------------+---------+-----------------+--------------+")
    print("| Forma de Pagamento | Pedidos | Total Recebido  | Participação |")
    print("+--------------------+---------+-----------------+--------------+")

    total_pedidos = 0
    total_geral = 0.0

    for item in dados:
        forma = item["forma_pagamento"].capitalize()
        qtd = item["qtd_pedidos"]
        valor = item["total_recebido"]
        pct = item["percentual"]

        total_pedidos += qtd
        total_geral += valor

        print(
            f"| {forma:<18} | {qtd:^7} | R$ {valor:>12.2f} | {pct:>10.1f}%  |"
        )

    print("+--------------------+---------+-----------------+--------------+")
    print(
        f"| {'TOTAL':<18} | {total_pedidos:^7} | R$ {total_geral:>12.2f} | {'100.0%':>11}  |"
    )
    print("+--------------------+---------+-----------------+--------------+")


# tela 3: rentabilidade por produto (ranking de vendas e margem)

def exibir_rentabilidade_produtos():
    periodo, titulo = escolher_periodo()
    if not periodo:
        return

    try:
        ranking = rentabilidade_produtos_motor(periodo)
    except (ValueError, sqlite3.Error) as erro:
        print(f"Erro ao gerar rentabilidade por produto: {erro}")
        return

    print(f"\n========== RENTABILIDADE POR PRODUTO ({titulo}) ==========")

    if not ranking:
        print("Nenhum item vendido em pedidos concluídos neste período.")
        return

    print("+----------------------+--------------+-----+-------------+-------------+-------------+--------+")
    print("| Produto              | Categoria    | Qtd | Receita     | Custo       | Lucro       | Margem |")
    print("+----------------------+--------------+-----+-------------+-------------+-------------+--------+")

    tot_qtd = 0
    tot_rec = 0.0
    tot_custo = 0.0
    tot_lucro = 0.0

    for item in ranking:
        nome = item["nome"][:20]
        cat = item["categoria"][:12]
        qtd = item["qtd_vendida"]
        rec = item["receita_total"]
        custo = item["custo_total"]
        lucro = item["lucro_total"]
        margem = item["margem_pct"]

        tot_qtd += qtd
        tot_rec += rec
        tot_custo += custo
        tot_lucro += lucro

        print(
            f"| {nome:<20} | {cat:<12} | {qtd:^3} | "
            f"R$ {rec:>8.2f} | R$ {custo:>8.2f} | R$ {lucro:>8.2f} | {margem:>5.1f}% |"
        )

    margem_geral = round((tot_lucro / tot_rec) * 100, 1) if tot_rec > 0 else 0.0

    print("+----------------------+--------------+-----+-------------+-------------+-------------+--------+")
    print(
        f"| {'TOTAL':<20} | {'-':^12} | {tot_qtd:^3} | "
        f"R$ {tot_rec:>8.2f} | R$ {tot_custo:>8.2f} | R$ {tot_lucro:>8.2f} | {margem_geral:>5.1f}% |"
    )
    print("+----------------------+--------------+-----+-------------+-------------+-------------+--------+")


# tela 4: custos de compras, perdas e capital parado no estoque

def exibir_custos_estoque():
    periodo, titulo = escolher_periodo()
    if not periodo:
        return

    try:
        dados = custos_estoque_motor(periodo)
    except (ValueError, sqlite3.Error) as erro:
        print(f"Erro ao gerar relatório de custos de estoque: {erro}")
        return

    print(f"\n========== CUSTOS E MOVIMENTAÇÕES DE ESTOQUE ({titulo}) ==========")
    print(f"Compras de insumos (entradas):  R$ {dados['total_compras']:.2f} ({dados['qtd_compras']} registro(s))")
    print(f"Consumo em vendas (saídas):     R$ {dados['total_saida_vendas']:.2f}")
    print(f"Prejuízo com perdas/descartes:  R$ {dados['total_perdas']:.2f} ({dados['qtd_perdas']} registro(s))")
    print(f"Insumos estornados (cancel.):   R$ {dados['total_estornos']:.2f}")
    print("-" * 60)
    print("POSIÇÃO ATUAL DO ESTOQUE:")
    print(f"Capital parado em estoque:      R$ {dados['valor_estoque_atual']:.2f}")
    print(f"Insumos ativos cadastrados:     {dados['total_insumos_ativos']}")
    print(f"Insumos em nível crítico:       {dados['insumos_criticos']}")
    print("=" * 60)


# tela 5: relatório de entregas, taxas por bairro e cancelamentos

def exibir_entregas_cancelamentos():
    periodo, titulo = escolher_periodo()
    if not periodo:
        return

    try:
        dados = entregas_cancelamentos_motor(periodo)
    except (ValueError, sqlite3.Error) as erro:
        print(f"Erro ao gerar relatório de entregas e cancelamentos: {erro}")
        return

    ent = dados["entrega"]
    ret = dados["retirada"]

    print(f"\n========== ENTREGAS E CANCELAMENTOS ({titulo}) ==========")
    print("COMPARATIVO DE ATENDIMENTO (PEDIDOS CONCLUÍDOS):")
    print(
        f"  Entrega:  {ent['qtd_pedidos']} pedido(s) | "
        f"Total: R$ {ent['total_faturado']:.2f} | "
        f"Taxas de entrega: R$ {ent['total_taxas']:.2f}"
    )
    print(
        f"  Retirada: {ret['qtd_pedidos']} pedido(s) | "
        f"Total: R$ {ret['total_faturado']:.2f}"
    )

    print("\nTAXAS DE ENTREGA POR BAIRRO:")
    if dados["bairros"]:
        for b in dados["bairros"]:
            print(
                f"  - {b['bairro']:<20} | {b['qtd_entregas']} entrega(s) | "
                f"Taxas: R$ {b['total_taxas']:.2f}"
            )
    else:
        print("  Nenhuma entrega concluída neste período.")

    print("\nCANCELAMENTOS NO PERÍODO:")
    print(
        f"  Pedidos cancelados: {dados['qtd_cancelados']} | "
        f"Valor total cancelado: R$ {dados['valor_cancelado']:.2f}"
    )
    print("=" * 60)


def menu_financeiro():
    while True:

        print("1 - Resumo Financeiro e Fechamento de Caixa")
        print("2 - Faturamento por Forma de Pagamento")
        print("3 - Rentabilidade por Produto (Ranking)")
        print("4 - Custos de Compras, Perdas e Estoque")
        print("5 - Relatório de Entregas e Cancelamentos")

        opcao = input("Escolha uma opção (ou 0 para voltar): ").strip()

        if opcao == "1":
            exibir_resumo_financeiro()
        elif opcao == "2":
            exibir_faturamento_pagamento()
        elif opcao == "3":
            exibir_rentabilidade_produtos()
        elif opcao == "4":
            exibir_custos_estoque()
        elif opcao == "5":
            exibir_entregas_cancelamentos()
        elif opcao == "0":
            break
        else:
            print("Opção inválida. Tente novamente.")