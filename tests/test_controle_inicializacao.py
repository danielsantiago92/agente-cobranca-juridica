import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Event

from controle_inicializacao import (
    obter_caminho_bloqueio,
    controlar_inicializacao
)


from controle_inicializacao import (
    obter_caminho_bloqueio,
    controlar_inicializacao,
    bloqueio_inicializacao_existe
)


class TestControleInicializacao(unittest.TestCase):

    def setUp(self):

        temporario = TemporaryDirectory()

        self.addCleanup(
            temporario.cleanup
        )

        self.raiz = Path(
            temporario.name
        )

        self.pasta_seguranca = (
            self.raiz
            / "AgenteCobrancaJuridica"
            / "seguranca"
        )

        caminho = patch(
            "controle_inicializacao.obter_pasta_seguranca",
            return_value=self.pasta_seguranca
        )

        caminho.start()

        self.addCleanup(
            caminho.stop
        )

        self.bloqueio = (
            self.pasta_seguranca.parent
            / "inicializacao.lock"
        )

    def criar_bloqueio_anterior(self):

        self.bloqueio.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.bloqueio.write_text(
            "Bloqueio anterior",
            encoding="utf-8"
        )

    def test_caminho_bloqueio(self):

        self.assertEqual(
            obter_caminho_bloqueio(),
            self.bloqueio
        )

    def test_sem_autorizacao(self):

        with self.assertRaises(PermissionError):

            with controlar_inicializacao():

                self.fail(
                    "Operacao indevida."
                )

        self.assertFalse(
            self.bloqueio.exists()
        )

    def test_autorizacao_invalida(self):

        for valor in (1, "True", None, False):

            with self.subTest(valor=valor):

                with self.assertRaises(
                    PermissionError
                ):

                    with controlar_inicializacao(
                        inicializacao_autorizada=valor
                    ):

                        self.fail(
                            "Autorizacao invalida aceita."
                        )

        self.assertFalse(
            self.bloqueio.exists()
        )

    def test_sem_autorizacao_nao_cria_pasta(self):

        with self.assertRaises(PermissionError):

            with controlar_inicializacao():

                pass

        self.assertFalse(
            self.bloqueio.parent.exists()
        )

    def test_criar_bloqueio(self):

        with controlar_inicializacao(
            inicializacao_autorizada=True
        ):

            self.assertTrue(
                self.bloqueio.is_file()
            )

    def test_remover_apos_sucesso(self):

        with controlar_inicializacao(
            inicializacao_autorizada=True
        ):

            pass

        self.assertFalse(
            self.bloqueio.exists()
        )

    def test_preservar_apos_falha(self):

        with self.assertRaises(RuntimeError):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                raise RuntimeError(
                    "Falha simulada."
                )

        self.assertTrue(
            self.bloqueio.is_file()
        )

    def test_preservar_apos_interrupcao(self):

        with self.assertRaises(KeyboardInterrupt):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                raise KeyboardInterrupt()

        self.assertTrue(
            self.bloqueio.is_file()
        )

    def test_preservar_apos_system_exit(self):

        with self.assertRaises(SystemExit):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                raise SystemExit(1)

        self.assertTrue(
            self.bloqueio.is_file()
        )

    def test_bloqueio_anterior(self):

        self.criar_bloqueio_anterior()

        with self.assertRaises(PermissionError):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                self.fail(
                    "Bloqueio anterior ignorado."
                )

    def test_preservar_conteudo_anterior(self):

        self.criar_bloqueio_anterior()

        antes = self.bloqueio.read_bytes()

        with self.assertRaises(PermissionError):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                pass

        self.assertEqual(
            antes,
            self.bloqueio.read_bytes()
        )

    def test_inicializacao_aninhada(self):

        with controlar_inicializacao(
            inicializacao_autorizada=True
        ):

            with self.assertRaises(
                PermissionError
            ):

                with controlar_inicializacao(
                    inicializacao_autorizada=True
                ):

                    self.fail(
                        "Inicializacao duplicada."
                    )

            self.assertTrue(
                self.bloqueio.exists()
            )

        self.assertFalse(
            self.bloqueio.exists()
        )

    def test_data_bloqueio_em_utc(self):

        with controlar_inicializacao(
            inicializacao_autorizada=True
        ):

            conteudo = self.bloqueio.read_text(
                encoding="utf-8"
            )

            data = datetime.fromisoformat(
                conteudo
            )

            self.assertEqual(
                data.utcoffset(),
                timedelta(0)
            )

    def test_falha_gravacao_preserva_bloqueio(self):

        with patch(
            "controle_inicializacao.os.fsync",
            side_effect=OSError(
                "Falha simulada de gravacao."
            )
        ):

            with self.assertRaises(OSError):

                with controlar_inicializacao(
                    inicializacao_autorizada=True
                ):

                    self.fail(
                        "Operacao deveria ser bloqueada."
                    )

        self.assertTrue(
            self.bloqueio.exists()
        )

    def test_nova_operacao_apos_sucesso(self):

        for _ in range(2):

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                self.assertTrue(
                    self.bloqueio.exists()
                )

            self.assertFalse(
                self.bloqueio.exists()
            )

    def test_inicializacao_simultanea(self):

        iniciado = Event()

        liberar = Event()

        def primeira_operacao():

            with controlar_inicializacao(
                inicializacao_autorizada=True
            ):

                iniciado.set()

                if not liberar.wait(timeout=10):

                    raise TimeoutError(
                        "Tempo limite atingido."
                    )

                return "CONCLUIDA"

        def segunda_operacao():

            try:

                with controlar_inicializacao(
                    inicializacao_autorizada=True
                ):

                    return "PERMITIDA"

            except PermissionError:

                return "BLOQUEADA"

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            primeira = executor.submit(
                primeira_operacao
            )

            try:

                self.assertTrue(
                    iniciado.wait(timeout=5)
                )

                segunda = executor.submit(
                    segunda_operacao
                )

                self.assertEqual(
                    segunda.result(timeout=5),
                    "BLOQUEADA"
                )

                self.assertTrue(
                    self.bloqueio.exists()
                )

            finally:

                liberar.set()

            self.assertEqual(
                primeira.result(timeout=5),
                "CONCLUIDA"
            )

        self.assertFalse(
            self.bloqueio.exists()
        )

    
    def test_detectar_bloqueio_ausente(self):

        self.assertFalse(
            bloqueio_inicializacao_existe()
        )

    def test_detectar_bloqueio_existente(self):

        self.criar_bloqueio_anterior()

        self.assertTrue(
            bloqueio_inicializacao_existe()
        )

    def test_detectar_bloqueio_ativo(self):

        with controlar_inicializacao(
            inicializacao_autorizada=True
        ):

            self.assertTrue(
                bloqueio_inicializacao_existe()
            )

        self.assertFalse(
            bloqueio_inicializacao_existe()
        )

    def test_detectar_diretorio_como_bloqueio(self):

        self.bloqueio.mkdir(
            parents=True
        )

        self.assertTrue(
            bloqueio_inicializacao_existe()
        )

    def test_falha_acesso_nao_indica_ausencia(self):

        with patch.object(
            Path,
            "lstat",
            side_effect=PermissionError(
                "Acesso negado."
            )
        ):

            with self.assertRaises(PermissionError):

                bloqueio_inicializacao_existe()


if __name__ == "__main__":

    unittest.main()
