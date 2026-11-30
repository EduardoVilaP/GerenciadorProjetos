"""
Modulo controlador de Projetos.
Gerencia criacao de projetos, associacao N:M de integrantes, publicacao no mural de avisos (HU 1)
e calculo de metricas de andamento do projeto (HU 2).
"""

from Dominio.Projeto.projeto import Projeto
from Dominio.Projeto.Aviso.aviso import Aviso


class ControladorProjeto:
    """Controlador responsavel por gerenciar operacoes sobre projetos."""

    def __init__(self, banco):
        self.banco = banco

    def visualizarProjeto(self, gerente):
        """Retorna todos os projetos sob responsabilidade do gerente informado."""
        return self.retornarProjetos(gerente)

    def retornarProjetos(self, gerente):
        """Consulta no banco de dados os projetos pertencentes a um gerente."""
        return self.banco.buscar_projetos_por_usuario(gerente)

    def criarProjeto(self, nomeProjeto, gerente):
        """Cria e registra um novo projeto no PostgreSQL. Acesso restrito ao cargo de Gerente."""
        projetos_existentes = self.retornarProjetos(gerente)
        for p in projetos_existentes:
            if p.get_nome() == nomeProjeto:
                return False

        project = Projeto(nomeProjeto, gerente)
        self.banco.registrar_projeto(project)
        return True

    def adicionarIntegrante(self, id_projeto, email_integrante, gerente):
        """Associa um integrante ja cadastrado no sistema a um projeto especifico (relacao N:M)."""
        projeto = self.banco.buscar_projeto(id_projeto)
        if not projeto:
            return False, "Projeto não encontrado."

        # Valida se quem esta tentando adicionar e o gerente dono do projeto
        if projeto.get_gerente().get_email() != gerente.get_email():
            return False, "Apenas o gerente responsável pelo projeto pode adicionar integrantes."

        # Verifica se o integrante existe no banco
        integrante = self.banco.buscar_usuario(email_integrante)
        if not integrante or integrante.get_papel() != "Integrante":
            return False, "Integrante não encontrado no sistema."

        # Verifica se o e-mail ja esta cadastrado no projeto
        if email_integrante in projeto.get_integrantes():
            return False, "Integrante já está associado a este projeto."

        # Persiste o vinculo na tabela associativa 'projeto_integrante' e atualiza o objeto em memoria
        self.banco.vincular_integrante_projeto(id_projeto, email_integrante)
        projeto.adicionar_integrante(email_integrante)
        return True, "Integrante vinculado ao projeto com sucesso!"

    def retornarProjetosIntegrante(self, integrante):
        """Retorna todos os projetos em que o integrante esta cadastrado."""
        return self.banco.buscar_projetos_por_usuario(integrante)

    def publicar_aviso(self, projeto, titulo: str, texto: str, gerente):
        """Valida e registra um novo comunicado do gerente no mural de avisos do projeto (HU 1)."""
        if projeto.get_gerente().get_email() != gerente.get_email():
            return {"erro": "Apenas o gerente do projeto pode publicar avisos."}, 403

        aviso = Aviso(titulo, texto, gerente, projeto)
        if not aviso.validar_aviso():
            return {"erro": "Título e texto do aviso são obrigatórios."}, 400

        self.banco.registrar_aviso(aviso)
        projeto.adicionar_aviso(aviso)

        return {
            "sucesso": True,
            "aviso": {
                "id": aviso.get_id(),
                "titulo": aviso.get_titulo(),
                "texto": aviso.get_texto(),
                "data": aviso.get_data(),
                "autor": gerente.get_nome()
            }
        }, 201

    def obterDetalhesProjeto(self, id_projeto, usuario):
        """
        Carrega os dados detalhados de um projeto conforme o perfil do usuario:
        - Gerente: visualiza todas as tarefas, integrantes, metricas de progresso (HU 2) e mural (HU 1).
        - Integrante: visualiza suas tarefas atribuidas, sua carga disponivel e o mural de avisos (HU 1).
        """
        projeto = id_projeto if hasattr(id_projeto, "get_id") else self.banco.buscar_projeto(id_projeto)
        if not projeto:
            return None

        papel = usuario.get_papel()
        email_usuario = usuario.get_email()

        todas_tarefas = projeto.get_tarefas()
        total_tarefas = len(todas_tarefas)

        # HU 2: Calcula porcentagem de tarefas concluidas e carga total das tarefas pendentes
        concluidas = sum(1 for t in todas_tarefas if t.get_status() == "Concluída")
        porcentagem_concluida = round((concluidas / total_tarefas) * 100, 1) if total_tarefas > 0 else 0.0
        carga_pendente = sum(t.get_carga() for t in todas_tarefas if t.get_status() != "Concluída")

        # Filtra as tarefas exibidas de acordo com o papel do usuario logado
        tarefas_filtradas = []
        for t in todas_tarefas:
            realizador = t.get_realizador()
            if papel == "Integrante" and realizador != email_usuario:
                continue

            tarefas_filtradas.append({
                "id": t.get_id(),
                "titulo": t.get_titulo(),
                "carga": t.get_carga(),
                "estimativa": t.get_estimativa(),
                "status": t.get_status(),
                "realizador": realizador
            })

        # Mapeia os integrantes e suas cargas caso o usuario logado seja o Gerente
        integrantes_detalhados = []
        if papel == "Gerente":
            for email_int in projeto.get_integrantes():
                u_int = self.banco.buscar_usuario(email_int)
                if u_int:
                    tarefas_do_integrante = [
                        t.get_titulo() for t in todas_tarefas if t.get_realizador() == email_int
                    ]
                    integrantes_detalhados.append({
                        "nome": u_int.get_nome(),
                        "email": u_int.get_email(),
                        "pontos_de_esforco": u_int.get_pontos_de_esforco() if hasattr(u_int, "get_pontos_de_esforco") else 0,
                        "tarefas_atribuidas": tarefas_do_integrante
                    })

        carga_disponivel = None
        if papel == "Integrante" and hasattr(usuario, "get_pontos_de_esforco"):
            carga_disponivel = usuario.get_pontos_de_esforco()

        # HU 1: Serializa a lista de avisos do mural para exibicao a toda a equipe
        avisos_serializados = [
            {
                "id": a.get_id(),
                "titulo": a.get_titulo(),
                "texto": a.get_texto(),
                "data": a.get_data(),
                "autor": a.get_gerente().get_nome()
            }
            for a in projeto.get_avisos()
        ]

        return {
            "id": projeto.get_id(),
            "nome": projeto.get_nome(),
            "gerente": projeto.get_gerente().get_email(),
            "papel_usuario": papel,
            "carga_disponivel": carga_disponivel,
            "progresso": {
                "total_tarefas": total_tarefas,
                "tarefas_concluidas": concluidas,
                "porcentagem_concluida": porcentagem_concluida,
                "carga_pendente": carga_pendente
            },
            "avisos": avisos_serializados,
            "tarefas": tarefas_filtradas,
            "integrantes": integrantes_detalhados
        }