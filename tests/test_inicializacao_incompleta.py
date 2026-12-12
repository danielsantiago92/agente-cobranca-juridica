import unittest

from estado_instalacao import (
    EVIDENCIAS_OBRIGATORIAS
)

from diagnostico_seguranca import (
    identificar_inicializacao_incompleta
)


class TestInicializacaoIncompleta(unittest.TestCase):

    def setUp(self):

        self.evidencias = {
            campo: False
            for campo in EVIDENCIAS_OBRIGATORIAS
        }

        self.evidencias["registro_instalacao"] = True

    def test_apenas_registro_presente(self):

        self.assertTrue(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_registro_ausente(self):

        self.evidencias["registro_instalacao"] = False

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_chave_presente(self):

        self.evidencias["chave_mestra"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_banco_presente(self):

        self.evidencias["banco_dados"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_backup_presente(self):

        self.evidencias["backups"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_recuperacao_banco_presente(self):

        self.evidencias["recuperacao_banco"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_recuperacao_local_presente(self):

        self.evidencias["recuperacao_local"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_recuperacao_externa_presente(self):

        self.evidencias["recuperacao_externa"] = True

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_evidencia_indeterminada(self):

        self.evidencias["recuperacao_externa"] = None

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_registro_indeterminado(self):

        self.evidencias["registro_instalacao"] = None

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_campo_obrigatorio_ausente(self):

        del self.evidencias["backups"]

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_campo_desconhecido(self):

        self.evidencias["campo_extra"] = False

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_evidencias_formato_invalido(self):

        for valor in (None, [], "", 123):

            with self.subTest(valor=valor):

                self.assertFalse(
                    identificar_inicializacao_incompleta(
                        valor
                    )
                )

    def test_registro_nao_booleano(self):

        self.evidencias["registro_instalacao"] = 1

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_evidencia_nao_booleana(self):

        self.evidencias["chave_mestra"] = 0

        self.assertFalse(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

    def test_evidencias_preservadas(self):

        original = self.evidencias.copy()

        self.assertTrue(
            identificar_inicializacao_incompleta(
                self.evidencias
            )
        )

        self.assertEqual(
            self.evidencias,
            original
        )


if __name__ == "__main__":

    unittest.main()
