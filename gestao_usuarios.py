
import sqlite3

import streamlit as st

from banco_dados import conectar

from usuarios import (
    cadastrar_usuario,
    consultar_usuarios,
    alterar_status_usuario,
    exigir_administrador
)

from permissoes import exigir_permissao

def mostrar_usuarios(usuario):

    exigir_permissao(
        usuario["perfil"],
        "Usuários"
    )

    conexao = conectar()

    try:

        exigir_administrador(
            conexao,
            usuario["id_usuario"]
        )

        usuarios = [
            dict(u)
            for u in consultar_usuarios(conexao)
        ]

    finally:

        conexao.close()

    st.subheader("Gerenciamento de usuários")

    resultado = st.session_state.pop(
        "resultado_usuarios",
        None
    )

    if resultado:

        st.success(resultado)

    total = len(usuarios)

    ativos = sum(
        u["ativo"] == 1
        for u in usuarios
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Total de usuários", total)

    col2.metric("Ativos", ativos)

    col3.metric("Inativos", total - ativos)

    st.dataframe(

        [
            {
                "ID": u["id_usuario"],
                "Nome": u["nome"],
                "Usuário": u["usuario"],
                "Perfil": u["perfil"],
                "Status": (
                    "ATIVO"
                    if u["ativo"]
                    else "INATIVO"
                )
            }

            for u in usuarios
        ],

        hide_index=True
    )

    st.divider()

    mostrar_cadastro(usuario)

    st.divider()

    mostrar_alteracao_status(
        usuario,
        usuarios
    )

def mostrar_cadastro(usuario):

    st.subheader("Cadastrar novo usuário")

    with st.form(
        "form_cadastro_usuario",
        clear_on_submit=True
    ):

        nome = st.text_input(
            "Nome completo"
        )

        login = st.text_input(
            "Nome de usuário"
        )

        senha = st.text_input(
            "Senha",
            type="password"
        )

        confirmacao = st.text_input(
            "Confirme a senha",
            type="password"
        )

        perfil = st.selectbox(
            "Perfil",
            [
                "FINANCEIRO",
                "CONSULTA",
                "ADMINISTRADOR"
            ]
        )

        cadastrar = st.form_submit_button(
            "Cadastrar usuário"
        )

    if not cadastrar:

        return

    if senha != confirmacao:

        st.warning(
            "As senhas não correspondem."
        )

        return

    conexao = conectar()

    try:

        conexao.execute("BEGIN IMMEDIATE")

        exigir_administrador(
            conexao,
            usuario["id_usuario"]
        )

        cadastrar_usuario(
            conexao,
            nome,
            login,
            senha,
            perfil
        )

        conexao.commit()

        st.session_state["resultado_usuarios"] = (
            "Usuário cadastrado com sucesso!"
        )

        st.rerun()

    except ValueError as erro:

        conexao.rollback()

        st.warning(str(erro))

    except sqlite3.IntegrityError:

        conexao.rollback()

        st.warning(
            "Não foi possível cadastrar. "
            "Verifique se o usuário já existe."
        )

    except Exception:

        conexao.rollback()

        st.error(
            "Falha durante o cadastro."
        )

    finally:

        conexao.close()

def mostrar_alteracao_status(
    usuario,
    usuarios
):

    st.subheader("Ativar ou desativar usuário")

    opcoes = {

        u["id_usuario"]: u

        for u in usuarios

        if u["id_usuario"] != usuario["id_usuario"]

    }

    if not opcoes:

        st.info(
            "Nenhum outro usuário cadastrado."
        )

        return

    id_usuario = st.selectbox(

        "Selecione o usuário",

        options=list(opcoes),

        format_func=lambda id: (
            opcoes[id]["nome"]
        )

    )

    selecionado = opcoes[id_usuario]

    st.write(
        "Perfil:",
        selecionado["perfil"]
    )

    st.write(
        "Status atual:",
        "ATIVO"
        if selecionado["ativo"]
        else "INATIVO"
    )

    with st.form(
        f"form_status_{id_usuario}"
    ):

        ativo = st.checkbox(

            "Usuário ativo",

            value=bool(
                selecionado["ativo"]
            )

        )

        salvar = st.form_submit_button(
            "Salvar status"
        )

    if not salvar:

        return

    conexao = conectar()

    try:

        conexao.execute("BEGIN IMMEDIATE")

        resultado = alterar_status_usuario(
            conexao,
            id_usuario,
            ativo,
            usuario["id_usuario"]
        )

        conexao.commit()

        st.session_state["resultado_usuarios"] = (
            resultado
        )

        st.rerun()

    except ValueError as erro:

        conexao.rollback()

        st.warning(str(erro))

    except Exception:

        conexao.rollback()

        st.error(
            "Falha ao atualizar o usuário."
        )

    finally:

        conexao.close()

        