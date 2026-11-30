import sqlite3
from banco import conectar
from setores.telas.pedidos import avancar_status_motor


# buscar entregas (fila ativa ou histórico, com filtro opcional por bairro)

def buscar_entregas(apenas_ativas=True, bairro=""):
    conexao = conectar()
    try:
        cursor = conexao.cursor()

        if apenas_ativas:
            status_filtro = "('aprovado', 'em preparo', 'saiu para entrega')"
            ordem = "ORDER BY p.id ASC"
        else:
            status_filtro = "('concluido', 'cancelado')"
            ordem = "ORDER BY p.id DESC"

        query = f"""
            SELECT p.id,
                   p.cliente,
                   pr.nome AS produto_nome,
                   p.quantidade,
                   p.valor_total,
                   p.taxa_entrega,
                   p.forma_pagamento,
                   p.bairro,
                   p.status,
                   p.data_hora
            FROM pedidos p
            INNER JOIN produtos pr ON p.produto_id = pr.id
            WHERE p.tipo_entrega = 'entrega'
              AND p.status IN {status_filtro}
        """
        parametros = []

        if bairro:
            query += " AND LOWER(p.bairro) LIKE ?"
            parametros.append(f"%{bairro.lower()}%")

        query += f" {ordem}"
        cursor.execute(query, parametros)
        return cursor.fetchall()
    finally:
        conexao.close()

