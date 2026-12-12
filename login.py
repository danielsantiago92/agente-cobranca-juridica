
import streamlit as st

from banco_dados import conectar

from usuarios import autenticar_usuario

from tentativas_login import (
    criar_tabela_tentativas,
    verificar_bloqueio,
    registrar_falha,
    limpar_tentativas,
    LIMITE_TENTATIVAS,
    MINUTOS_BLOQUEIO
)

from sessao import (
    iniciar_sessao,
    registrar_atividade,
    verificar_expiracao,
    encerrar_sessao
)

def mostrar_login():

    st.title("⚖️ Gestão Inteligente de Honorários")

    st.caption(
        "Sistema de gestão financeira jurídica"
    )

    st.subheader("Acesso ao sistema")

    aviso = st.session_state.pop(
        "aviso_sessao",
        None
    )

    if aviso:

        st.warning(aviso)

    with st.form("form_login"):

        usuario = st.text_input("Usuário")

        senha = st.text_input(
            "Senha",
            type="password"
        )

        entrar = st.form_submit_button(
            "Entrar"
        )

    if not entrar:

        return

    if not usuario.strip() or not senha:

        st.warning(
            "Informe o usuário e a senha."
        )

        return

    conexao = conectar()

    try:

        criar_tabela_tentativas(conexao)

        conexao.commit()

        conexao.execute("BEGIN IMMEDIATE")

        if verificar_bloqueio(conexao, usuario):

            conexao.commit()

            st.error(
                "Acesso temporariamente bloqueado. "
                "Tente novamente mais tarde."
            )

            return

        usuario_autenticado = autenticar_usuario(
            conexao,
            usuario,
            senha
        )

        if usuario_autenticado is None:

            tentativas = registrar_falha(
                conexao,
                usuario
            )

            conexao.commit()

            if tentativas >= LIMITE_TENTATIVAS:

                st.error(
                    "Limite de tentativas atingido. "
                    f"Aguarde {MINUTOS_BLOQUEIO} minutos."
                )

            else:

                st.error(
                    "Usuário ou senha inválidos."
                )

            return

        limpar_tentativas(
            conexao,
            usuario
        )

        conexao.commit()

        st.session_state["usuario_logado"] = (
            usuario_autenticado
        )

        iniciar_sessao(st.session_state)

        st.rerun()

    except Exception:

        conexao.rollback()

        st.error(
            "Não foi possível realizar o login."
        )

    finally:

        conexao.close()

def expirar_sessao():

    encerrar_sessao(st.session_state)

    st.session_state["aviso_sessao"] = (
        "Sua sessão expirou por segurança. "
        "Entre novamente."
    )

    st.rerun()

def verificar_login():

    usuario = st.session_state.get(
        "usuario_logado"
    )

    if usuario is None:

        mostrar_login()

        st.stop()

    if verificar_expiracao(st.session_state):

        expirar_sessao()

    conexao = conectar()

    try:

        registro = conexao.execute("""
            SELECT
                id_usuario,
                nome,
                usuario,
                perfil

            FROM usuarios

            WHERE id_usuario = ?

            AND ativo = 1

        """, (
            usuario["id_usuario"],
        )).fetchone()

    except Exception:

        st.error(
            "Não foi possível validar a sessão."
        )

        st.stop()

    finally:

        conexao.close()

    if registro is None:

        encerrar_sessao(st.session_state)

        st.rerun()

    st.session_state["usuario_logado"] = (
        dict(registro)
    )

    registrar_atividade(st.session_state)

    return dict(registro)

@st.fragment(run_every="10s")
def monitorar_sessao():

    if "usuario_logado" not in st.session_state:

        st.rerun()

    if verificar_expiracao(st.session_state):

        expirar_sessao()

def mostrar_logout(usuario):

    monitorar_sessao()

    st.sidebar.divider()

    st.sidebar.write(
        f'Usuário: {usuario["nome"]}'
    )

    st.sidebar.caption(
        f'Perfil: {usuario["perfil"]}'
    )

    if st.sidebar.button("Sair"):

        encerrar_sessao(st.session_state)

        st.rerun()

def obter_responsavel():

    usuario = verificar_login()

    return (
        f'{usuario["nome"]} '
        f'({usuario["usuario"]}) '
        f'[ID: {usuario["id_usuario"]}]'
    )