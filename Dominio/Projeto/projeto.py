class Projeto:
    def __init__(self, nome: str, gerente, id_projeto: int = None):
        self.__id = id_projeto
        self.__nome = nome
        self.__gerente = gerente
        self.__integrantes = []
        self.__tarefas = []
        self.__avisos = []

    def get_id(self) -> int:
        return self.__id

    def set_id(self, id_projeto: int):
        self.__id = id_projeto

    def get_nome(self) -> str:
        return self.__nome

    def get_gerente(self):
        return self.__gerente

    def get_integrantes(self) -> list:
        return self.__integrantes

    def adicionar_integrante(self, email: str):
        if email not in self.__integrantes:
            self.__integrantes.append(email)

    def get_tarefas(self) -> list:
        return self.__tarefas

    def adicionar_tarefa(self, tarefa):
        self.__tarefas.append(tarefa)

    def adicionar_aviso(self, aviso):
        self.__avisos.append(aviso)

    def get_avisos(self) -> list:
        return self.__avisos