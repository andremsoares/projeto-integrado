import os
import sys
import threading

sys.dont_write_bytecode = True

import streamlit as st

st.set_page_config(
    page_title="Forno Flow — Gestão de Restaurante",
    page_icon="🍕",
    layout="wide",
)

from banco import inicializar_banco
from autenticacao import (
    gerente_configurado,
    listar_usuarios_acesso,
    definir_senha_motor,
    autenticar_motor,
)
from web.estilo import aplicar_estilo_global, renderizar_logo
from web.telas_gerente import tela_gerente
from web.telas_financeiro import tela_financeiro
from web.telas_cozinha import tela_cozinha
from web.telas_delivery import tela_delivery

aplicar_estilo_global()

if st.session_state.get("encerrar_app"):
    renderizar_logo(subtitulo="badge")
    st.title("👋 Sistema Encerrado")
    st.success(
        "O servidor foi finalizado com segurança. Você já pode fechar esta aba do navegador."
    )
    threading.Timer(1.0, os._exit, args=(0,)).start()
    st.stop()

inicializar_banco()

if "usuario_logado" not in st.session_state:
    st.session_state["usuario_logado"] = None


def _botao_sair_sistema(chave="btn_confirmar_saida"):
    st.divider()
    _, col_sair = st.columns([3, 1])
    with col_sair:
        with st.popover("🚪 Sair do Sistema", use_container_width=True):
            st.warning("Deseja realmente encerrar o sistema?")
            if st.button(
                "Confirmar Saída",
                key=chave,
                type="primary",
                use_container_width=True,
            ):
                st.session_state["encerrar_app"] = True
                st.rerun()


def tela_primeiro_acesso():
    renderizar_logo(subtitulo="badge")
    st.subheader("Configuração Inicial")
    st.warning(
        "Nenhuma senha de administrador foi definida ainda. "
        "Crie a senha do **Gerente** para inicializar o sistema."
    )

    with st.form("form_primeiro_acesso"):
        st.subheader("1. Senha Obrigatória do Gerente")
        col1, col2 = st.columns(2)
        with col1:
            senha_gerente = st.text_input("Nova senha do Gerente (mín. 4 caracteres)", type="password")
        with col2:
            conf_gerente = st.text_input("Confirme a senha do Gerente", type="password")

        st.divider()
        st.subheader("2. Senhas das Demais Áreas (Opcional agora)")
        st.caption("Áreas deixadas em branco permanecem bloqueadas até o gerente configurá-las.")

        senhas_setores = {}
        for setor in ("cozinha", "financeiro", "delivery"):
            c1, c2 = st.columns(2)
            with c1:
                s = st.text_input(f"Senha — {setor.capitalize()}", type="password", key=f"init_{setor}")
            with c2:
                c = st.text_input(f"Confirmar — {setor.capitalize()}", type="password", key=f"conf_{setor}")
            senhas_setores[setor] = (s, c)

        enviado = st.form_submit_button("Salvar Configuração Inicial", type="primary", use_container_width=True)

    if enviado:
        if senha_gerente != conf_gerente:
            st.error("As senhas do Gerente não coincidem.")
            return

        for setor, (s, c) in senhas_setores.items():
            if s or c:
                if s != c:
                    st.error(f"As senhas de '{setor.capitalize()}' não coincidem.")
                    return
                if len(s.strip()) < 4:
                    st.error(f"A senha de '{setor.capitalize()}' deve ter pelo menos 4 caracteres.")
                    return

        ok, msg = definir_senha_motor("gerente", senha_gerente)
        if not ok:
            st.error(msg)
            return

        for setor, (s, _) in senhas_setores.items():
            if s.strip():
                definir_senha_motor(setor, s)

        st.success("Configuração concluída! Redirecionando para o login...")
        st.rerun()

    _botao_sair_sistema("btn_confirmar_saida_init")


def tela_login():
    renderizar_logo(subtitulo="badge")

    usuarios = [dict(u) for u in listar_usuarios_acesso()]
    mapa_por_nome = {u["usuario"]: u for u in usuarios}

    col_esq, col_dir = st.columns([1.2, 1])

    with col_esq:
        st.subheader("Entrar no Painel")
        opcoes_perfis = [u["usuario"] for u in usuarios]
        perfil_escolhido = st.selectbox(
            "Selecione o perfil de acesso",
            options=opcoes_perfis,
            format_func=lambda nome: f"{mapa_por_nome[nome]['tipo']} - {nome.capitalize()}",
        )

        dados_perfil = mapa_por_nome[perfil_escolhido]

        if dados_perfil["configurada"] == 0:
            st.error(
                f"A senha da área **{perfil_escolhido.capitalize()}** ainda não foi criada. "
                "Entre como **Gerente** para liberar o acesso."
            )
        else:
            with st.form("form_login"):
                senha = st.text_input(
                    f"Senha de {perfil_escolhido.capitalize()}",
                    type="password",
                )
                entrar = st.form_submit_button("Entrar", type="primary", use_container_width=True)

            if entrar:
                registro, mensagem = autenticar_motor(perfil_escolhido, senha)
                if registro is None:
                    st.error(mensagem)
                else:
                    st.session_state["usuario_logado"] = dict(registro)
                    st.rerun()

    with col_dir:
        st.subheader("Status dos Perfis")
        tabela_status = [
            {
                "Opção": u["tipo"],
                "Perfil": u["usuario"].capitalize(),
                "Status": "🟢 Ativo" if u["configurada"] == 1 else "🔴 Bloqueado",
            }
            for u in usuarios
        ]
        st.dataframe(tabela_status, use_container_width=True, hide_index=True)

    _botao_sair_sistema("btn_confirmar_saida_login")


def exibir_area_logada(usuario):
    with st.sidebar:
        renderizar_logo()
        st.markdown(f"**Perfil:** {usuario['usuario'].capitalize()}")
        st.divider()
        if st.button("Sair / Trocar Perfil", use_container_width=True):
            st.session_state["usuario_logado"] = None
            st.rerun()

    tipo = usuario["tipo"]

    if tipo == 1:
        tela_gerente()
    elif tipo == 2:
        tela_cozinha()
    elif tipo == 3:
        tela_financeiro()
    elif tipo == 4:
        tela_delivery()


if not gerente_configurado():
    tela_primeiro_acesso()
elif st.session_state["usuario_logado"] is None:
    tela_login()
else:
    exibir_area_logada(st.session_state["usuario_logado"])