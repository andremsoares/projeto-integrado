import streamlit as st

def notificar(mensagem, tipo="sucesso"):
    """Salva uma notificação para sobreviver ao st.rerun()."""
    if "notificacoes_pendentes" not in st.session_state:
        st.session_state["notificacoes_pendentes"] = []
    st.session_state["notificacoes_pendentes"].append((tipo, mensagem))


def exibir_notificacoes():
    """Exibe e limpa as notificações salvas após o recarregamento."""
    pendentes = st.session_state.pop("notificacoes_pendentes", [])
    for tipo, mensagem in pendentes:
        if tipo == "sucesso":
            st.toast(mensagem, icon="✅")
            st.success(f"✅ {mensagem}") 
        elif tipo == "aviso":
            st.toast(mensagem, icon="⚠️")
            st.warning(f"⚠️ {mensagem}")
        else:
            st.toast(mensagem, icon="❌")
            st.error(f"❌ {mensagem}")