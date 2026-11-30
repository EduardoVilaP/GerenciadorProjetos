from gerente import Gerente
from projeto import Projeto

class Aviso:
    def __init__(self, id, titulo, texto, data, gerente, projeto):
        self.__id = id
        self.__titulo = titulo
        self.__texto = texto
        self.__data = data
        self.__gerente = gerente
        self.__projeto = projeto

    def get_id(self):
        return self.__id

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
        self.__titulo = novo_titulo
        self.__texto = novo_texto

    def validar_aviso(self):
        try:
            id_valido = int(self.__id) > 0
        except (TypeError, ValueError):
            return False

        campos_ok = bool(
            id_valido
            and str(self.__titulo).strip()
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