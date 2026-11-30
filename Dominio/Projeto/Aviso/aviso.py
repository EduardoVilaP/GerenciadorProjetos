"""
Modulo da entidade de dominio Aviso.
Representa um comunicado publicado pelo gerente no mural de um projeto (HU 1).
"""

from gerente import Gerente
from projeto import Projeto


class Aviso:
    """Entidade que modela um aviso/comunicado dentro de um projeto."""

    def __init__(self, id, titulo, texto, data, gerente, projeto):
        self.__id = id
        self.__titulo = titulo
        self.__texto = texto
        self.__data = data
        self.__gerente = gerente
        self.__projeto = projeto

    def get_id(self):
        return self.__id

    def set_id(self, id_aviso):
        """Atualiza o ID do aviso apos a insercao no banco de dados (SERIAL)."""
        self.__id = id_aviso

    def get_titulo(self):
        return self.__titulo

    def get_texto(self):
        return self.__texto

    def get_data(self):
        return self.__data

    def get_gerente(self):
        return self.__gerente

    def get_projeto(self):
        return self.__projeto

    def atualizar_conteudo(self, novo_titulo, novo_texto):
        """Atualiza o titulo e o corpo do texto de um aviso existente."""
        self.__titulo = novo_titulo
        self.__texto = novo_texto

    def validar_aviso(self):
        """Valida se os campos obrigatorios, o gerente autor e o projeto associado sao validos."""
        if self.__id is not None:
            try:
                if int(self.__id) <= 0:
                    return False
            except (TypeError, ValueError):
                return False

        campos_ok = bool(
            str(self.__titulo).strip()
            and str(self.__texto).strip()
            and str(self.__data).strip()
        )

        gerente_ok = (
            self.__gerente is not None
            and hasattr(self.__gerente, "get_papel")
            and self.__gerente.get_papel() == "Gerente"
        )

        projeto_ok = (
            self.__projeto is not None
            and hasattr(self.__projeto, "get_nome")
        )

        return campos_ok and gerente_ok and projeto_ok