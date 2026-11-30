"""
Modulo controlador de Tarefas.
Gerencia criacao, validacao de dependencias via grafo (prevencao de ciclos),
atribuicao manual/automatica e conclusao de tarefas com relatorio no PostgreSQL.
"""

from Dominio.Projeto.Tarefa.tarefa import Tarefa
from Dominio.Algoritmos.BalanceadorGrafos.balanceador_carga import BalanceadorCarga


class ControladorTarefa:
    """Controlador responsavel por gerenciar operacoes relacionadas a tarefas."""

    def __init__(self, banco, grafo):
        self.banco = banco
        self.grafo = grafo

    def listar_tarefas(self):
        """Retorna uma lista com todas as tarefas cadastradas no PostgreSQL."""
        lista_tarefas = []
        for t in self.banco.buscar_todas_tarefas():
            lista_tarefas.append({
                "id": t.get_id(),
                "titulo": t.get_titulo(),
                "carga": t.get_carga(),
                "estimativa": t.get_estimativa(),
                "status": t.get_status(),
                "pre_requisitos": [req.get_id() for req in t.get_pre_requisitos()]
            })
        return lista_tarefas, 200

    def criar_tarefa(self, email_solicitante, titulo, carga, estimativa, status="Pendente", pre_requisitos=None, id_projeto=None):
        """Cria e registra uma nova tarefa no banco. Acesso restrito a usuarios com o papel 'Gerente'."""
        usuario_gerente = self.banco.buscar_usuario(email_solicitante)

        if not usuario_gerente or usuario_gerente.get_papel() != "Gerente":
            return {"erro": "Apenas gerentes podem criar tarefas."}, 403

        if not titulo:
            return {"erro": "O título da tarefa é obrigatório."}, 400

        if not id_projeto:
            return {"erro": "O projeto da tarefa é obrigatório."}, 400

        nova_tarefa = Tarefa(
            titulo=titulo,
            carga=carga,
            estimativa=estimativa,
            pre_requisitos=pre_requisitos if pre_requisitos else []
        )
        if status:
            nova_tarefa.atualizar_status(status)

        # Persiste a tarefa no PostgreSQL vinculada ao projeto
        self.banco.registrar_tarefa(nova_tarefa, id_projeto)

        return {"sucesso": True, "mensagem": "Tarefa criada com sucesso!"}, 201

    def vincular_dependencias(self, tarefa_destino, novas_dependencias):
        """
        Vincula uma lista de pre-requisitos (Objetos Tarefa) a uma tarefa de destino,
        validando ciclos no grafo e persistindo os vinculos na tabela 'txt'.
        """
        if not tarefa_destino:
            return {"sucesso": False, "mensagem": "A tarefa de destino não pode ser nula."}, 400

        if not novas_dependencias:
            return {"sucesso": False, "mensagem": "A lista de dependências está vazia."}, 400

        # 1. Validacao de ciclos no grafo ANTES de salvar qualquer coisa
        for dep in novas_dependencias:
            if self.grafo.possui_ciclo(tarefa_destino, dep):
                return {
                    "sucesso": False,
                    "mensagem": f"A inclusão de '{dep.get_titulo()}' cria um ciclo. Operação abortada."
                }, 400

        # 2. Se passou no teste do grafo, vincula as dependencias sem duplicar
        ha_dependencia_pendente = False
        for dep in novas_dependencias:
            if dep not in tarefa_destino.get_pre_requisitos():
                tarefa_destino.adicionar_pre_requisitos(dep)

            if dep.get_status() != "Concluída":
                ha_dependencia_pendente = True

        # 3. Atualizacao do status com base nas dependencias
        if ha_dependencia_pendente:
            tarefa_destino.atualizar_status("Bloqueada")
        else:
            tarefa_destino.atualizar_status("Pendente")

        # 4. Persiste o novo status e as dependencias no PostgreSQL
        self.banco.atualizar_tarefa(tarefa_destino)

        return {"sucesso": True, "mensagem": "Dependências vinculadas com sucesso."}, 200

    def atribuir_tarefa(self, projeto, tarefa, email_gerente, email_integrante=None):
        """
        Atribui uma tarefa pendente a um integrante de forma manual ou automatica (via BalanceadorCarga),
        descontando os pontos de esforco e persistindo a alteracao no banco.
        """
        if projeto.get_gerente().get_email() != email_gerente:
            return {"erro": "Acesso negado."}, 403

        if tarefa.get_status() != "Pendente":
            return {"erro": "A tarefa não está pendente."}, 400

        # Verifica se todos os pre-requisitos ja foram concluidos
        for pre_req in tarefa.get_pre_requisitos():
            if pre_req.get_status() != "Concluída":
                return {"erro": "Pré-requisitos não concluídos."}, 400

        integrantes_projeto = []
        for email in projeto.get_integrantes():
            u = self.banco.buscar_usuario(email)
            if u:
                integrantes_projeto.append(u)

        if email_integrante:
            # Modo de atribuicao manual
            integrante_selecionado = self.banco.buscar_usuario(email_integrante)
            if not integrante_selecionado or email_integrante not in projeto.get_integrantes():
                return {"erro": "Integrante não encontrado no projeto."}, 404

            carga_disponivel = integrante_selecionado.get_pontos_de_esforco()
            carga_tarefa = tarefa.get_carga()

            if carga_disponivel >= carga_tarefa:
                integrante_selecionado.set_pontos_de_esforco(carga_disponivel - carga_tarefa)
                tarefa.set_realizador(integrante_selecionado.get_email())
                tarefa.atualizar_status("Em Andamento")

                # Persiste a atribuicao e o novo saldo de pontos no PostgreSQL
                self.banco.atualizar_tarefa(tarefa)
                self.banco.atualizar_usuario(integrante_selecionado)

                return {"sucesso": True, "mensagem": f"Tarefa atribuída manualmente a {integrante_selecionado.get_nome()}."}, 200
            else:
                return {"erro": "O integrante selecionado não possui pontos de esforço suficientes."}, 400
        else:
            # Modo de atribuicao automatica utilizando o algoritmo de balanceamento
            resultado_atribuicoes, falhas = BalanceadorCarga.executar_autodelegacao([tarefa], integrantes_projeto)

            if resultado_atribuicoes:
                nome = resultado_atribuicoes[0]["integrante_nome"]
                integrante_escolhido = self.banco.buscar_usuario(tarefa.get_realizador())

                self.banco.atualizar_tarefa(tarefa)
                if integrante_escolhido:
                    self.banco.atualizar_usuario(integrante_escolhido)

                return {"sucesso": True, "mensagem": f"Autodelegação realizada com sucesso. Tarefa atribuída a {nome}."}, 200
            else:
                return {"erro": "Nenhum integrante possui capacidade disponível para assumir a tarefa."}, 400

    def atualizar_status_tarefa(self, tarefa, novo_status, relatorio=None):
        """
        Atualiza o status de uma tarefa. Na conclusao, exige relatorio obrigatorio,
        libera tarefas dependentes bloqueadas e devolve os pontos de esforco ao integrante.
        """
        if novo_status == "Concluída":
            if not relatorio:
                return {"erro": "Relatório obrigatório para concluir a tarefa."}, 400

            tarefa.adicionar_relatorio(relatorio)
            tarefa.atualizar_status("Concluída")

            # Grava o relatorio de conclusao e o status da tarefa no PostgreSQL
            self.banco.registrar_relatorio(
                titulo=relatorio.get_titulo(),
                texto=relatorio.get_texto(),
                id_tarefa=tarefa.get_id(),
                email_integrante=tarefa.get_realizador(),
                data=relatorio.get_data()
            )
            self.banco.atualizar_tarefa(tarefa)

            # Verifica todas as tarefas que dependiam desta e desbloqueia as que nao tem mais pendencias
            for t in self.banco.buscar_todas_tarefas():
                if any(pr.get_id() == tarefa.get_id() for pr in t.get_pre_requisitos()):
                    outro_pendente = any(
                        pr.get_status() != "Concluída" and pr.get_id() != tarefa.get_id()
                        for pr in t.get_pre_requisitos()
                    )
                    if not outro_pendente and t.get_status() == "Bloqueada":
                        t.atualizar_status("Pendente")
                        self.banco.atualizar_tarefa(t)

            # Devolve os pontos de esforco da tarefa concluida ao integrante realizador
            if tarefa.get_realizador():
                u = self.banco.buscar_usuario(tarefa.get_realizador())
                if u:
                    u.set_pontos_de_esforco(u.get_pontos_de_esforco() + tarefa.get_carga())
                    self.banco.atualizar_usuario(u)

            return {"sucesso": True, "mensagem": "Relatório salvo, tarefa concluída e dependências liberadas."}, 200

        tarefa.atualizar_status(novo_status)
        self.banco.atualizar_tarefa(tarefa)
        return {"sucesso": True, "mensagem": "Status atualizado com sucesso."}, 200