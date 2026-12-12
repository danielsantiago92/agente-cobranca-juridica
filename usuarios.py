
import sqlite3

from getpass import getpass

from banco_dados import conectar

from seguranca import (
    gerar_hash_senha,
    verificar_senha
)


PERFIS_PERMITIDOS = {
    "ADMINISTRADOR",
    "FINANCEIRO",
    "CONSULTA"
}


def criar_tabela_usuarios(conexao):

    conexao.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (

            id_usuario INTEGER PRIMARY KEY
                AUTOINCREMENT,

            nome TEXT NOT NULL,

            usuario TEXT NOT NULL UNIQUE,

            senha_hash TEXT NOT NULL,

            perfil TEXT NOT NULL CHECK (
                perfil IN (
                    'ADMINISTRADOR',
                    'FINANCEIRO',
                    'CONSULTA'
                )
            ),

            ativo INTEGER NOT NULL DEFAULT 1
                CHECK (ativo IN (0, 1)),

            data_criacao TEXT NOT NULL
                DEFAULT CURRENT_TIMESTAMP

        )
    """)


def cadastrar_usuario(
    conexao,
    nome,
    usuario,
    senha,
    perfil
):

    nome = nome.strip()

    usuario = usuario.strip().lower()

    perfil = perfil.strip().upper()

    if not nome or not usuario:

        raise ValueError(
            "Nome e usuário são obrigatórios."
        )

    if perfil not in PERFIS_PERMITIDOS:

        raise ValueError(
            "Perfil inválido."
        )

    senha_hash = gerar_hash_senha(senha)

    cursor = conexao.execute("""
        INSERT INTO usuarios (
            nome,
            usuario,
            senha_hash,
            perfil
        )

        VALUES (?, ?, ?, ?)

    """, (
        nome,
        usuario,
        senha_hash,
        perfil
    ))

    return cursor.lastrowid


def autenticar_usuario(
    conexao,
    usuario,
    senha
):

    usuario = usuario.strip().lower()

    registro = conexao.execute("""
        SELECT *
        FROM usuarios

        WHERE usuario = ?

        AND ativo = 1

    """, (usuario,)).fetchone()

    if registro is None:

        return None

    if not verificar_senha(
        senha,
        registro["senha_hash"]
    ):

        return None

    return {
        "id_usuario": registro["id_usuario"],
        "nome": registro["nome"],
        "usuario": registro["usuario"],
        "perfil": registro["perfil"]
    }


def consultar_usuarios(conexao):

    return conexao.execute("""
        SELECT
            id_usuario,
            nome,
            usuario,
            perfil,
            ativo,
            data_criacao

        FROM usuarios

        ORDER BY nome

    """).fetchall()


def exigir_administrador(conexao, id_responsavel):

    registro = conexao.execute("""
        SELECT perfil, ativo
        FROM usuarios
        WHERE id_usuario = ?
    """, (id_responsavel,)).fetchone()

    if (
        registro is None
        or not registro["ativo"]
        or registro["perfil"] != "ADMINISTRADOR"
    ):

        raise PermissionError(
            "Operação exclusiva do administrador."
        )

def alterar_status_usuario(
    conexao,
    id_usuario,
    ativo,
    id_responsavel
):

    exigir_administrador(
        conexao,
        id_responsavel
    )

    if id_usuario == id_responsavel:

        raise ValueError(
            "Você não pode alterar o status "
            "da própria conta."
        )

    cursor = conexao.execute("""
        UPDATE usuarios

        SET ativo = ?

        WHERE id_usuario = ?

    """, (
        int(bool(ativo)),
        id_usuario
    ))

    if cursor.rowcount == 0:

        raise ValueError(
            "Usuário não encontrado."
        )

    return "Status atualizado com sucesso!"


def main():

    conexao = conectar()

    try:

        criar_tabela_usuarios(conexao)

        conexao.commit()

        quantidade = conexao.execute("""
            SELECT COUNT(*)
            FROM usuarios
        """).fetchone()[0]

        if quantidade > 0:

            print(
                "O cadastro inicial já foi realizado."
            )

            return

        print(
            "\n=== CADASTRO DO ADMINISTRADOR ===\n"
        )

        nome = input(
            "Nome completo: "
        )

        usuario = input(
            "Nome de usuário: "
        )

        senha = getpass(
            "Crie sua senha: "
        )

        confirmacao = getpass(
            "Confirme sua senha: "
        )

        if senha != confirmacao:

            print("As senhas não correspondem.")

            return

        conexao.execute("BEGIN IMMEDIATE")

        quantidade = conexao.execute("""
            SELECT COUNT(*)
            FROM usuarios
        """).fetchone()[0]

        if quantidade > 0:

            conexao.rollback()

            print("Cadastro inicial já realizado.")

            return

        id_usuario = cadastrar_usuario(
            conexao,
            nome,
            usuario,
            senha,
            "ADMINISTRADOR"
        )

        conexao.commit()

        print(
            "\nAdministrador cadastrado com sucesso!"
        )

        print(
            f"ID do usuário: {id_usuario}"
        )

    except ValueError as erro:

        conexao.rollback()

        print(erro)

    except sqlite3.IntegrityError:

        conexao.rollback()

        print("Não foi possível cadastrar o usuário.")

    except Exception:

        conexao.rollback()

        print("Falha durante o cadastro.")

    finally:

        conexao.close()


if __name__ == "__main__":

    main()

