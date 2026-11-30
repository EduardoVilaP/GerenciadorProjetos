"""
Modulo controlador de Avisos.
Gerencia criacao, listagem e edicao de comunicados no mural dos projetos (HU 1),
persistindo as operacoes atraves da fachada BancoDados no PostgreSQL.
"""

from Projeto.Aviso.aviso import Aviso


class ControladorAvisos:
    """Controlador responsavel pelas operacoes do Mural de Avisos."""

    def __init__(self, banco):
        self.banco = banco

    def criar_aviso(self, email_solicitante, id_projeto, titulo, texto, data):
        """Valida e registra um novo aviso publicado pelo gerente responsavel pelo projeto."""
        usuario = self.banco.buscar_usuario(email_solicitante)
        if usuario is None or usuario.get_papel() != "Gerente":
            return {"erro": "Apenas gerentes podem publicar avisos."}, 403

        try:
            id_proj_int = int(id_projeto)
        except (TypeError, ValueError):
            return {"erro": "ID do projeto inválido."}, 400

        projeto = self.banco.buscar_projeto(id_proj_int)
        if projeto is None:
            return {"erro": "Projeto não encontrado."}, 404

        if projeto.get_gerente().get_email() != email_solicitante:
            return {"erro": "Apenas o gerente responsável pelo projeto pode publicar avisos."}, 403

        titulo_limpo = str(titulo or "").strip()
        texto_limpo = str(texto or "").strip()
        data_limpa = str(data or "").strip()

        if not titulo_limpo or not texto_limpo or not data_limpa:
            return {"erro": "Preencha título, data e texto do aviso."}, 400

        # Instancia o aviso com ID temporario; o banco atribuira o SERIAL definitivo
        aviso = Aviso(
            id=1,
            titulo=titulo_limpo,
            texto=texto_limpo,
            data=data_limpa,
            gerente=usuario,
            projeto=projeto,
        )

        if not aviso.validar_aviso():
            return {"erro": "Falha na validação interna do aviso."}, 400

        id_registrado = self.banco.registrar_aviso(aviso)

        return {
            "mensagem": "Aviso publicado com sucesso!",
            "id": id_registrado,
        }, 201

    def listar_avisos_projeto(self, id_projeto, email_usuario=None):
        """Lista os avisos de um projeto para o gerente ou integrantes vinculados a ele."""
        projeto = self.banco.buscar_projeto(int(id_projeto)) if id_projeto is not None else None
        if projeto is None:
            return {"erro": "Projeto não encontrado."}, 404

        if email_usuario is not None:
            usuario = self.banco.buscar_usuario(email_usuario)
            if usuario is None:
                return {"erro": "Usuário não encontrado."}, 404

            eh_gerente_do_projeto = (
                usuario.get_papel() == "Gerente"
                and projeto.get_gerente().get_email() == email_usuario
            )
            eh_integrante_do_projeto = (
                usuario.get_papel() == "Integrante"
                and email_usuario in projeto.get_integrantes()
            )
            if not (eh_gerente_do_projeto or eh_integrante_do_projeto):
                return {"erro": "Acesso negado a este projeto."}, 403

        avisos_projeto = self.banco.buscar_avisos_por_projeto(projeto)
        avisos_formatados = []

        for aviso in avisos_projeto:
            gerente = aviso.get_gerente()
            avisos_formatados.append({
                "id": aviso.get_id(),
                "titulo": aviso.get_titulo(),
                "texto": aviso.get_texto(),
                "data": aviso.get_data(),
                "autor": gerente.get_nome() if hasattr(gerente, "get_nome") else "",
            })

        return avisos_formatados, 200

    def atualizar_aviso(self, email_solicitante, id_aviso, novo_titulo, novo_texto):
        """Permite ao gerente autor editar o titulo e o texto de um aviso no banco."""
        usuario = self.banco.buscar_usuario(email_solicitante)
        if usuario is None or usuario.get_papel() != "Gerente":
            return {"erro": "Apenas gerentes podem editar avisos."}, 403

        aviso = self.banco.buscar_aviso(int(id_aviso))
        if aviso is None:
            return {"erro": "Aviso não encontrado."}, 404

        if aviso.get_gerente().get_email() != email_solicitante:
            return {"erro": "Apenas o gerente autor pode editar este aviso."}, 403

        if not (str(novo_titulo or "").strip() and str(novo_texto or "").strip()):
            return {"erro": "Título e texto não podem ficar vazios."}, 400

        aviso.atualizar_conteudo(novo_titulo.strip(), novo_texto.strip())
        self.banco.atualizar_aviso(aviso)
        return {"mensagem": "Aviso atualizado com sucesso!"}, 200