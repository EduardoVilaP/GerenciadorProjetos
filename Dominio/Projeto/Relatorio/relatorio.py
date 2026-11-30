from datetime import datetime

class Relatorio:
    def __init__(self, texto: str, titulo: str = "Relatório de Conclusão", tarefa=None, integrante=None, data: str = None, id_relatorio: int = None):
        self.__id = id_relatorio
        self.__titulo = titulo
        self.__texto = texto
        self.__tarefa = tarefa
        self.__integrante = integrante
        self.__data_envio = data if data else datetime.now().strftime("%d/%m/%Y %H:%M")

    def get_id(self):
        return self.__id

    def get_titulo(self) -> str:
        return self.__titulo

    def get_texto(self) -> str:
        return self.__texto

    def get_data(self) -> str:
        return self.__data_envio