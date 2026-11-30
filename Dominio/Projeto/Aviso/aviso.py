from datetime import datetime

class Aviso:
    def __init__(self, titulo: str, texto: str, gerente, projeto, data: str = None, id_aviso: int = None):
        self.__id = id_aviso
        self.__titulo = titulo
        self.__texto = texto
        self.__data = data if data else datetime.now().strftime("%d/%m/%Y %H:%M")
        self.__gerente = gerente
        self.__projeto = projeto

    def get_id(self) -> int:
        return self.__id

    def set_id(self, id_aviso: int):
        self.__id = id_aviso

    def get_titulo(self) -> str:
        return self.__titulo

    def get_texto(self) -> str:
        return self.__texto

    def get_data(self) -> str:
        return self.__data

    def get_gerente(self):
        return self.__gerente

    def get_projeto(self):
        return self.__projeto

    def atualizar_conteudo(self, novo_titulo: str, novo_texto: str):
        self.__titulo = novo_titulo
        self.__texto = novo_texto

    def validar_aviso(self) -> bool:
        titulo_valido = bool(self.__titulo and self.__titulo.strip())
        texto_valido = bool(self.__texto and self.__texto.strip())
        return titulo_valido and texto_valido and self.__gerente is not None and self.__projeto is not None