
import streamlit as st

from datetime import date

from banco_dados import conectar
from financeiro import (
    analisar_financeiro,
    gerar_resumo,
    formatar_moeda
)

from conformidade import analisar_conformidade
from cobrancas import consultar_cobrancas
from relatorio import gerar_relatorio

from aprovacao import (
    listar_pendentes,
    aprovar_cobranca,
    cancelar_cobranca
)

from comunicacao import preparar_comunicacoes

from clientes import (
    consultar_clientes,
    atualizar_contatos
)

from auditoria import (
    criar_tabela_auditoria,
    consultar_auditoria
)

from comunicacao_manual import registrar_simulacao

from canais import alterar_canal

from login import (
    verificar_login,
    mostrar_logout,
    obter_responsavel
)

from permissoes import (
    obter_paginas_permitidas,
    exigir_permissao
)

from gestao_usuarios import mostrar_usuarios

from seguranca_operacional import (
    exigir_seguranca_operacional
)


st.set_page_config(
    page_title="Gestão de Honorários",
    page_icon="⚖️",
    layout="wide"
)

def carregar_dados():

    conexao = conectar()

    try:

        parcelas = analisar_financeiro(conexao)

        resumo = gerar_resumo(parcelas)

        parcelas = analisar_conformidade(parcelas)

        cobrancas = [
            dict(c)
            for c in consultar_cobrancas(conexao)
        ]

        return parcelas, resumo, cobrancas

    finally:

        conexao.close()

def mostrar_resumo(resumo):

    st.subheader("Resumo financeiro")

    col1, col2 = st.columns(2)
    col3, col4 = st.columns(2)

    col1.metric(
        "Total contratado",
        formatar_moeda(resumo["total_contratado"])
    )

    col2.metric(
        "Total recebido",
        formatar_moeda(resumo["total_recebido"])
    )

    col3.metric(
        "Saldo a receber",
        formatar_moeda(resumo["saldo_total"])
    )

    col4.metric(
        "Saldo vencido",
        formatar_moeda(resumo["saldo_vencido"])
    )

    st.divider()

    st.subheader("Distribuição financeira")

    st.bar_chart({
        "Recebido": [
            resumo["total_recebido"] / 100
        ],
        "Vencido": [
            resumo["saldo_vencido"] / 100
        ],
        "Vence hoje": [
            resumo["saldo_vence_hoje"] / 100
        ],
        "A vencer": [
            resumo["saldo_a_vencer"] / 100
        ]
    })

    st.write(
        "Pagamentos pendentes:",
        formatar_moeda(
            resumo["pagamentos_pendentes"]
        )
    )

def filtrar_cliente(parcelas):

    clientes = sorted({
        p["nome"] for p in parcelas
    })

    cliente = st.selectbox(
        "Selecionar cliente",
        ["Todos"] + clientes
    )

    if cliente == "Todos":
        return parcelas

    return [
        p for p in parcelas
        if p["nome"] == cliente
    ]

def mostrar_inadimplencia(parcelas):

    st.subheader("Clientes com parcelas vencidas")

    vencidas = [
        p for p in parcelas
        if p["dias_atraso"] > 0
        and p["saldo_centavos"] > 0
    ]

    vencidas = filtrar_cliente(vencidas)

    total = sum(
        p["saldo_centavos"]
        for p in vencidas
    )

    st.metric(
        "Saldo vencido",
        formatar_moeda(total)
    )

    dados = [
        {
            "Cliente": p["nome"],
            "Contrato": p["numero_contrato"],
            "Saldo": formatar_moeda(
                p["saldo_centavos"]
            ),
            "Dias de atraso": p["dias_atraso"],
            "Elegível": (
                "Sim" if p["cobranca_permitida"]
                else "Não"
            )
        }
        for p in vencidas
    ]

    st.dataframe(
        dados,
        hide_index=True
    )

def mostrar_parcelas(parcelas):

    st.subheader("Controle de parcelas")

    parcelas = filtrar_cliente(parcelas)

    dados = [
        {
            "Cliente": p["nome"],
            "Contrato": p["numero_contrato"],
            "Tipo": p["tipo_honorario"],
            "Parcela": p["numero_parcela"],
            "Vencimento": date.fromisoformat(
                p["data_vencimento"]
            ).strftime("%d/%m/%Y"),
            "Valor": formatar_moeda(
                p["valor_centavos"]
            ),
            "Pago": formatar_moeda(
                p["valor_pago"]
            ),
            "Saldo": formatar_moeda(
                p["saldo_centavos"]
            ),
            "Status": p["status_financeiro"]
        }
        for p in parcelas
    ]

    st.dataframe(
        dados,
        hide_index=True
    )

def mostrar_bloqueios(parcelas):

    st.subheader("Bloqueios de conformidade")

    bloqueadas = [
        p for p in parcelas
        if p["dias_atraso"] > 0
        and p["saldo_centavos"] > 0
        and not p["cobranca_permitida"]
    ]

    total = sum(
        p["saldo_centavos"]
        for p in bloqueadas
    )

    st.metric(
        "Saldo vencido bloqueado",
        formatar_moeda(total)
    )

    dados = [
        {
            "Cliente": p["nome"],
            "Contrato": p["numero_contrato"],
            "Saldo": formatar_moeda(
                p["saldo_centavos"]
            ),
            "Motivo": p["motivo_conformidade"]
        }
        for p in bloqueadas
    ]

    st.dataframe(
        dados,
        hide_index=True
    )

def mostrar_cobrancas(cobrancas):

    st.subheader("Histórico de cobranças")

    status = st.selectbox(
        "Filtrar por status",
        [
            "Todos",
            "PENDENTE",
            "APROVADA",
            "CANCELADA",
            "BLOQUEADA",
            "ENVIADA",
            "ERRO"
        ]
    )

    if status != "Todos":

        cobrancas = [
            c for c in cobrancas
            if c["status"] == status
        ]

    dados = [
        {
            "ID": c["id_cobranca"],
            "Cliente": c["nome"],
            "Contrato": c["numero_contrato"],
            "Canal": c["canal"],
            "Saldo registrado": formatar_moeda(
                c["saldo_centavos"]
            ),
            "Status": c["status"]
        }
        for c in cobrancas
    ]

    st.dataframe(
        dados,
        hide_index=True
    )

def mostrar_relatorios():

    st.subheader("Relatórios gerenciais")

    st.write(
        "Gere o relatório financeiro em Excel."
    )

    if st.button("Gerar relatório"):

        conexao = conectar()

        try:

            arquivo = gerar_relatorio(conexao)

            st.session_state["relatorio"] = (
                arquivo.read_bytes()
            )

            st.session_state["nome_relatorio"] = (
                arquivo.name
            )

            st.success("Relatório gerado com sucesso!")

        finally:

            conexao.close()

    if "relatorio" in st.session_state:

        st.download_button(
            label="Baixar relatório Excel",
            data=st.session_state["relatorio"],
            file_name=st.session_state["nome_relatorio"],
            mime=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            )
        )


def mostrar_aprovacoes():

    if "resultado_canal" in st.session_state:

        st.success(
            st.session_state.pop("resultado_canal")
        )

    st.subheader("Central de aprovação")

    st.info(
        "A aprovação não realiza o envio "
        "automático da mensagem."
    )

    if "resultado_aprovacao" in st.session_state:

        st.info(
            st.session_state.pop("resultado_aprovacao")
        )

    conexao = conectar()

    try:

        pendentes = [
            dict(c)
            for c in listar_pendentes(conexao)
        ]

    finally:

        conexao.close()

    st.metric(
        "Cobranças aguardando aprovação",
        len(pendentes)
    )

    if not pendentes:

        st.success("Nenhuma cobrança pendente.")

        return

    opcoes = {
        c["id_cobranca"]: c
        for c in pendentes
    }

    id_cobranca = st.selectbox(
        "Selecionar cobrança",
        list(opcoes),
        format_func=lambda id: (
            f"{id} - {opcoes[id]['nome']}"
        )
    )

    cobranca = opcoes[id_cobranca]

    st.write("Cliente:", cobranca["nome"])

    st.metric(
        "Saldo registrado",
        formatar_moeda(
            cobranca["saldo_centavos"]
        )
    )

    st.subheader("Mensagem para revisão")

    st.text(cobranca["mensagem"])

    mostrar_selecao_canal(cobranca)

    st.divider()

    with st.form(
        key=f"aprovacao_{id_cobranca}"
    ):

        responsavel = obter_responsavel()

        st.write(
            "Responsável:",
            responsavel
        )

        confirmado = st.checkbox(
            "Conferi os dados e a mensagem."
        )

        motivo = st.text_area(
            "Motivo do cancelamento"
        )

        col1, col2 = st.columns(2)

        aprovar = col1.form_submit_button(
            "Aprovar cobrança"
        )

        cancelar = col2.form_submit_button(
            "Cancelar cobrança"
        )

    if not aprovar and not cancelar:
        return

    if aprovar:

        if not responsavel.strip():
            st.warning("Informe o responsável.")
            return

        if not confirmado:
            st.warning("Confirme a revisão.")
            return

    if cancelar:

        if not responsavel.strip():

            st.warning("Informe o responsável.")
            return

        if not motivo.strip():

            st.warning("Informe o motivo.")
            return

    conexao = conectar()

    try:

        conexao.execute("BEGIN IMMEDIATE")

        if aprovar:

            resultado = aprovar_cobranca(
                conexao,
                id_cobranca,
                responsavel
            )

        else:

            resultado = cancelar_cobranca(
                conexao,
                id_cobranca,
                motivo,
                responsavel
            )
        conexao.commit()

    except Exception:

        conexao.rollback()

        st.error(
            "Não foi possível concluir a operação."
        )

        return

    finally:

        conexao.close()

    st.session_state["resultado_aprovacao"] = (
        resultado
    )

    st.rerun()


def mostrar_comunicacao():

    st.subheader("Central de comunicação")

    st.info(
        "Modo de simulação. "
        "Nenhuma mensagem será enviada automaticamente."
    )

    conexao = conectar()

    try:

        comunicacoes = preparar_comunicacoes(
            conexao
        )

    finally:

        conexao.close()

    liberadas = [
        c for c in comunicacoes
        if c["comunicacao_permitida"]
    ]

    bloqueadas = [
        c for c in comunicacoes
        if not c["comunicacao_permitida"]
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total analisado",
        len(comunicacoes)
    )

    col2.metric(
        "Liberadas",
        len(liberadas)
    )

    col3.metric(
        "Bloqueadas",
        len(bloqueadas)
    )

    st.divider()

    if not comunicacoes:

        st.info("Nenhuma cobrança aprovada.")

        return

    for c in comunicacoes:

        with st.expander(
            f'{c["nome"]} - '
            f'{formatar_moeda(c["saldo_centavos"])}'
        ):

            st.write("ID:", c["id_cobranca"])

            st.write("Canal:", c["canal"])

            st.write(
                "Saldo:",
                formatar_moeda(
                    c["saldo_centavos"]
                )
            )

            if c["comunicacao_permitida"]:

                st.success(
                    "Mensagem liberada para simulação."
                )

                st.code(
                    c["mensagem"],
                    language=None
                )

            else:

                st.error("Comunicação bloqueada.")

                st.write(
                    "Motivo:",
                    c["motivo_comunicacao"]
                )

    mostrar_simulacao(comunicacoes)


def mostrar_clientes():

    st.subheader("Cadastro de contatos")

    st.info(
        "Ambiente de simulação. "
        "Utilize somente dados fictícios."
    )

    conexao = conectar()

    try:

        clientes = [
            dict(c)
            for c in consultar_clientes(conexao)
        ]

    finally:

        conexao.close()

    st.metric(
        "Total de clientes",
        len(clientes)
    )

    if not clientes:

        st.warning("Nenhum cliente cadastrado.")

        return

    opcoes = {
        c["id_cliente"]: c
        for c in clientes
    }

    id_cliente = st.selectbox(
        "Selecionar cliente",
        list(opcoes),
        format_func=lambda codigo: (
            opcoes[codigo]["nome"]
        )
    )

    cliente = opcoes[id_cliente]

    col1, col2 = st.columns(2)

    col1.metric(
        "Cliente ativo",
        "Sim" if cliente["ativo"] else "Não"
    )

    col2.metric(
        "Cobrança bloqueada",
        "Sim" if cliente["cobranca_bloqueada"]
        else "Não"
    )

    with st.form(
        key=f"contato_{id_cliente}"
    ):

        telefone = st.text_input(
            "Telefone",
            value=cliente["telefone"] or ""
        )

        email = st.text_input(
            "E-mail",
            value=cliente["email"] or ""
        )

        verificado = st.checkbox(
            "Confirmo que conferi os contatos informados.",
            value=False
        )

        salvar = st.form_submit_button(
            "Salvar contatos"
        )

    if salvar:

        conexao = conectar()

        try:

            resultado = atualizar_contatos(
                conexao,
                id_cliente,
                telefone,
                email,
                verificado
            )

            conexao.commit()

            st.success(resultado)

        except ValueError as erro:

            conexao.rollback()

            st.warning(str(erro))

        except Exception:

            conexao.rollback()

            st.error(
                "Não foi possível salvar os contatos."
            )

        finally:

            conexao.close()


def mostrar_auditoria():

    st.subheader("Histórico de auditoria")

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        registros = [
            dict(registro)
            for registro in consultar_auditoria(
                conexao
            )
        ]

    finally:

        conexao.close()

    total = len(registros)

    aprovacoes = sum(
        1 for r in registros
        if r["evento"] == "APROVACAO"
    )

    cancelamentos = sum(
        1 for r in registros
        if r["evento"] == "CANCELAMENTO"
    )

    bloqueios = sum(
        1 for r in registros
        if r["evento"] == "BLOQUEIO"
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total de eventos", total)

    col2.metric("Aprovações", aprovacoes)

    col3.metric("Cancelamentos", cancelamentos)

    col4.metric("Bloqueios", bloqueios)

    if not registros:

        st.info(
            "Nenhum evento de auditoria registrado."
        )

        return

    eventos = ["Todos"] + sorted({
        r["evento"]
        for r in registros
    })

    evento_selecionado = st.selectbox(
        "Filtrar por evento",
        eventos
    )

    if evento_selecionado != "Todos":

        registros = [
            r for r in registros
            if r["evento"] == evento_selecionado
        ]

    tabela = []

    for registro in registros:

        tabela.append({

            "ID": registro["id_auditoria"],

            "Cobrança": registro["id_cobranca"],

            "Cliente": registro["nome"],

            "Evento": registro["evento"],

            "Responsável": registro["responsavel"],

            "Detalhes": registro["detalhes"],

            "Data UTC": registro["data_evento"]

        })

    st.dataframe(
        tabela,
        hide_index=True
    )

    st.caption(
        f"Eventos exibidos: {len(tabela)}"
    )



def mostrar_simulacao(comunicacoes):

    st.divider()

    st.subheader("Registrar simulação")

    if not comunicacoes:

        st.info("Nenhuma cobrança aprovada.")

        return

    opcoes = {
        c["id_cobranca"]: (
            f'{c["nome"]} - '
            f'{formatar_moeda(c["saldo_centavos"])}'
        )
        for c in comunicacoes
    }

    with st.form("form_simulacao"):

        id_cobranca = st.selectbox(
            "Selecione a cobrança",
            options=list(opcoes.keys()),
            format_func=lambda id: opcoes[id]
        )

        responsavel = obter_responsavel()

        st.write(
            "Responsável:",
            responsavel
        )

        confirmacao = st.checkbox(
            "Confirmo que esta operação "
            "é apenas uma simulação."
        )

        registrar = st.form_submit_button(
            "Registrar simulação"
        )

    if not registrar:

        return

    if not responsavel.strip():

        st.warning("Informe o responsável.")

        return

    if not confirmacao:

        st.warning("Confirme a simulação.")

        return

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        conexao.execute("BEGIN IMMEDIATE")

        resultado = registrar_simulacao(
            conexao,
            id_cobranca,
            responsavel
        )

        conexao.commit()

        if resultado == "Simulação registrada com sucesso!":

            st.success(resultado)

        else:

            st.warning(resultado)

    except Exception:

        conexao.rollback()

        st.error(
            "Não foi possível registrar a simulação."
        )

    finally:

        conexao.close()


def mostrar_selecao_canal(cobranca):

    st.subheader("Canal de comunicação")

    canal_atual = cobranca["canal"]

    st.write(f"Canal atual: {canal_atual}")

    canais = ["WHATSAPP", "EMAIL"]

    id_cobranca = cobranca["id_cobranca"]

    with st.form(f"form_canal_{id_cobranca}"):

        novo_canal = st.selectbox(
            "Selecione o canal",
            canais,
            index=canais.index(canal_atual)
        )

        responsavel = obter_responsavel()

        st.write(
            "Responsável:",
            responsavel
        )
        salvar = st.form_submit_button(
            "Salvar canal"
        )

    if not salvar:

        return

    if not responsavel.strip():

        st.warning("Informe o responsável.")

        return

    conexao = conectar()

    try:

        criar_tabela_auditoria(conexao)

        conexao.commit()

        conexao.execute("BEGIN IMMEDIATE")

        resultado = alterar_canal(
            conexao,
            id_cobranca,
            novo_canal,
            responsavel
        )

        conexao.commit()

        if resultado == "Canal alterado com sucesso!":

            st.session_state["resultado_canal"] = (
                resultado
            )

            st.rerun()

        else:

            st.warning(resultado)

    except Exception:

        conexao.rollback()

        st.error(
            "Não foi possível alterar o canal."
        )

    finally:

        conexao.close()


def main():

    try:
        exigir_seguranca_operacional()

    except PermissionError:

        st.error(
            "Sistema temporariamente indisponível. "
            "Procure o administrador."
        )

        st.stop()

    usuario = verificar_login()

    st.sidebar.title("⚖️ Escritório")

    mostrar_logout(usuario)

    perfil = usuario["perfil"]

    paginas = obter_paginas_permitidas(
        perfil
    )

    if not paginas:

        st.error("Perfil sem permissões.")

        st.stop()

    pagina = st.sidebar.radio(
        "Menu de navegação",
        paginas
    )

    try:

        exigir_permissao(
            perfil,
            pagina
        )

    except PermissionError:

        st.error("Acesso não autorizado.")

        st.stop()

    st.sidebar.divider()

    st.sidebar.caption(
        "Assistente de Gestão de Honorários"
    )

    st.sidebar.info("Modo de simulação")

    st.title("Gestão Inteligente de Honorários")

    st.caption(
        f"Posição financeira: "
        f"{date.today().strftime('%d/%m/%Y')}"
    )

    parcelas, resumo, cobrancas = carregar_dados()

    if pagina == "Visão geral":

        mostrar_resumo(resumo)

    elif pagina == "Clientes":

        mostrar_clientes()

    elif pagina == "Inadimplência":

        mostrar_inadimplencia(parcelas)

    elif pagina == "Parcelas":

        mostrar_parcelas(parcelas)

    elif pagina == "Bloqueios":

        mostrar_bloqueios(parcelas)

    elif pagina == "Cobranças":

        mostrar_cobrancas(cobrancas)

    elif pagina == "Aprovações":

        mostrar_aprovacoes()

    elif pagina == "Comunicação":

        mostrar_comunicacao()

    elif pagina == "Auditoria":

        mostrar_auditoria()

    elif pagina == "Relatórios":

        mostrar_relatorios()

    elif pagina == "Usuários":

        mostrar_usuarios(usuario)


if __name__ == "__main__":

    main()
