import unittest

from unittest.mock import patch

from io import StringIO

from contextlib import redirect_stdout

from estado_instalacao import (
    EVIDENCIAS_OBRIGATORIAS
)

from diagnostico_seguranca import (
    diagnosticar_seguranca,
    main
)


class TestDiagnosticoSeguranca(unittest.TestCase):

    def setUp(self):


        bloqueio = patch(
            "diagnostico_seguranca."
            "bloqueio_inicializacao_existe",
            return_value=False
        )

        self.bloqueio = bloqueio.start()

        self.addCleanup(
            bloqueio.stop
        )

        self.evidencias = {
            campo: False
            for campo in EVIDENCIAS_OBRIGATORIAS
        }

        estado = patch(
            "diagnostico_seguranca."
            "consultar_estado_armazenamento",
            return_value="AUSENTE"
        )

        self.estado = estado.start()

        self.addCleanup(
            estado.stop
        )

        investigar = patch(
            "diagnostico_seguranca."
            "investigar_instalacao",
            return_value=self.evidencias
        )

        self.investigar = investigar.start()

        self.addCleanup(
            investigar.stop
        )

        registro = patch(
            "diagnostico_seguranca."
            "consultar_estado_registro",
            return_value="AUSENTE"
        )

        self.registro = registro.start()

        self.addCleanup(
            registro.stop
         )

    def test_chave_protegida(self):

        self.estado.return_value = "DPAPI"

        self.registro.return_value = "VALIDO"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "CHAVE_PROTEGIDA"
        )

    def test_protegida_sem_registro(self):

        self.estado.return_value = "DPAPI"

        self.evidencias["chave_mestra"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "PROTEGIDA_SEM_REGISTRO"
        )

    def test_migracao_necessaria(self):

        self.estado.return_value = "LEGADO"

        self.evidencias["chave_mestra"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "MIGRACAO_NECESSARIA"
        )

    def test_sem_evidencias(self):

        self.assertEqual(
            diagnosticar_seguranca(),
            "SEM_EVIDENCIAS_DE_INSTALACAO"
        )

    def test_registro_sem_chave(self):

        self.registro.return_value = "VALIDO"

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "POSSIVEL_INICIALIZACAO_INCOMPLETA"
        )

    def test_banco_sem_chave(self):

        self.evidencias["banco_dados"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INSTALACAO_SEM_CHAVE"
        )

    def test_backup_sem_chave(self):

        self.evidencias["backups"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INSTALACAO_SEM_CHAVE"
        )

    def test_recuperacao_local_sem_chave(self):

        self.evidencias["recuperacao_local"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INSTALACAO_SEM_CHAVE"
        )

    def test_recuperacao_externa_sem_chave(self):

        self.evidencias["recuperacao_externa"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INSTALACAO_SEM_CHAVE"
        )

    def test_diagnostico_indeterminado(self):

        self.evidencias["recuperacao_externa"] = None

        self.assertEqual(
            diagnosticar_seguranca(),
            "DIAGNOSTICO_INDETERMINADO"
        )

    def test_evidencias_incompletas(self):

        self.investigar.return_value = {}

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_evidencia_positiva_prevalece(self):

        self.registro.return_value = "VALIDO"

        self.evidencias["recuperacao_externa"] = None

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INSTALACAO_SEM_CHAVE"
        )


    def test_estado_chave_desconhecido(self):

        self.estado.return_value = "DESCONHECIDO"

        with self.assertRaises(RuntimeError):

            diagnosticar_seguranca()

    def test_estado_instalacao_desconhecido(self):

        with patch(
            "diagnostico_seguranca."
            "classificar_instalacao",
            return_value="DESCONHECIDO"
        ):

            with self.assertRaises(RuntimeError):

                diagnosticar_seguranca()

    def test_falha_consulta_chave(self):

        self.estado.side_effect = OSError(
            "Falha simulada"
        )

        with self.assertRaises(OSError):

            diagnosticar_seguranca()

        self.investigar.assert_not_called()

    def test_falha_investigacao(self):

        self.investigar.side_effect = PermissionError(
            "Acesso negado"
        )

        with self.assertRaises(PermissionError):

            diagnosticar_seguranca()

    def test_consultas_executadas_uma_vez(self):

        diagnosticar_seguranca()

        self.estado.assert_called_once_with()

        self.investigar.assert_called_once_with()

        self.registro.assert_called_once_with()


    def test_interface_diagnostico(self):

        self.estado.return_value = "LEGADO"

        self.evidencias["chave_mestra"] = True

        saida = StringIO()

        with redirect_stdout(saida):

            main()

        resultado = saida.getvalue()

        self.assertIn(
            "MIGRACAO_NECESSARIA",
            resultado
        )

        self.assertIn(
            "Nenhum arquivo foi modificado.",
            resultado
        )
    
    def test_registro_invalido(self):

        self.registro.return_value = "INVALIDO"

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INVALIDO"
        )

    def test_registro_inacessivel(self):

        self.registro.return_value = "INACESSIVEL"

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INACESSIVEL"
        )

    def test_dpapi_com_registro_invalido(self):

        self.estado.return_value = "DPAPI"

        self.registro.return_value = "INVALIDO"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INVALIDO"
        )

    def test_legado_com_registro_invalido(self):

        self.estado.return_value = "LEGADO"

        self.registro.return_value = "INVALIDO"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INVALIDO"
        )

    def test_dpapi_com_registro_inacessivel(self):

        self.estado.return_value = "DPAPI"

        self.registro.return_value = "INACESSIVEL"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INACESSIVEL"
        )

    def test_legado_com_registro_inacessivel(self):

        self.estado.return_value = "LEGADO"

        self.registro.return_value = "INACESSIVEL"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "REGISTRO_INACESSIVEL"
        )

    def test_chave_ausente_com_evidencia_positiva(self):

        self.evidencias["chave_mestra"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_dpapi_sem_evidencia_da_chave(self):

        self.estado.return_value = "DPAPI"

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_legado_sem_evidencia_da_chave(self):

        self.estado.return_value = "LEGADO"

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_registro_valido_sem_evidencia(self):

        self.registro.return_value = "VALIDO"

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_registro_ausente_com_evidencia_positiva(self):

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_evidencia_chave_indeterminada(self):

        self.evidencias["chave_mestra"] = None

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_evidencia_registro_indeterminada(self):

        self.evidencias["registro_instalacao"] = None

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_evidencia_chave_nao_booleana(self):

        self.estado.return_value = "DPAPI"

        self.evidencias["chave_mestra"] = 1

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_evidencia_registro_nao_booleana(self):

        self.evidencias["registro_instalacao"] = 0

        self.assertEqual(
            diagnosticar_seguranca(),
            "EVIDENCIAS_INCONSISTENTES"
        )

    def test_estado_registro_desconhecido(self):

        self.registro.return_value = "DESCONHECIDO"

        with self.assertRaises(RuntimeError):

            diagnosticar_seguranca()

    
    def test_inicializacao_bloqueada(self):

        self.bloqueio.return_value = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INICIALIZACAO_BLOQUEADA"
        )

    def test_bloqueio_inacessivel(self):

        self.bloqueio.side_effect = (
            PermissionError(
                "Acesso negado."
            )
        )

        self.assertEqual(
            diagnosticar_seguranca(),
            "BLOQUEIO_INACESSIVEL"
        )

    def test_bloqueio_indeterminado(self):

        for valor in (None, 0, 1, "False"):

            with self.subTest(valor=valor):

                self.bloqueio.return_value = valor

                self.assertEqual(
                    diagnosticar_seguranca(),
                    "DIAGNOSTICO_INDETERMINADO"
                )

    def test_bloqueio_impede_consultas(self):

        self.bloqueio.return_value = True

        diagnosticar_seguranca()

        self.estado.assert_not_called()

        self.investigar.assert_not_called()

        self.registro.assert_not_called()

    def test_bloqueio_prevalece_sobre_dpapi(self):

        self.bloqueio.return_value = True

        self.estado.return_value = "DPAPI"

        self.registro.return_value = "VALIDO"

        self.evidencias["chave_mestra"] = True

        self.evidencias["registro_instalacao"] = True

        self.assertEqual(
            diagnosticar_seguranca(),
            "INICIALIZACAO_BLOQUEADA"
        )

    def test_consultar_bloqueio_uma_vez(self):

        diagnosticar_seguranca()

        self.bloqueio.assert_called_once_with()
  

if __name__ == "__main__":

    unittest.main()
