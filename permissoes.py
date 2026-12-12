
PERMISSOES = {

    "ADMINISTRADOR": (
        "Visão geral",
        "Clientes",
        "Inadimplência",
        "Parcelas",
        "Bloqueios",
        "Cobranças",
        "Aprovações",
        "Comunicação",
        "Auditoria",
        "Relatórios",
        "Usuários"
    ),

    "FINANCEIRO": (
        "Visão geral",
        "Clientes",
        "Inadimplência",
        "Parcelas",
        "Bloqueios",
        "Cobranças",
        "Comunicação",
        "Relatórios"
    ),

    "CONSULTA": (
        "Visão geral",
    )

}


def obter_paginas_permitidas(perfil):

    return list(
        PERMISSOES.get(perfil, ())
    )


def verificar_permissao(perfil, pagina):

    paginas = obter_paginas_permitidas(
        perfil
    )

    return pagina in paginas


def exigir_permissao(perfil, pagina):

    if not verificar_permissao(
        perfil,
        pagina
    ):

        raise PermissionError(
            "Acesso não autorizado."
        )


def main():

    for perfil in PERMISSOES:

        print(f"\n=== {perfil} ===")

        paginas = obter_paginas_permitidas(
            perfil
        )

        for pagina in paginas:

            print(f" - {pagina}")


if __name__ == "__main__":

    main()

