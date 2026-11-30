"""
Modulo de Persistencia da aplicacao.
Implementa os padroes de projeto Singleton e Facade (Fachada) para centralizar
o acesso e as operacoes SQL no banco de dados PostgreSQL.
"""

import os

# Evita erro de decodificacao (UnicodeDecodeError) no driver psycopg2 em sistemas Windows em portugues
os.environ["PGLOCALEDIR"] = "none"

import psycopg2
from Dominio.Equipe.Gerente.gerente import Gerente
from Dominio.Equipe.Integrante.integrante import Integrante
from Dominio.Projeto.projeto import Projeto
from Dominio.Projeto.Tarefa.tarefa import Tarefa
from Dominio.Projeto.Aviso.aviso import Aviso


class BancoDados:
    """
    Fachada de comunicacao com o PostgreSQL.
    Garante uma unica instancia de conexao ativa durante toda a execucao da aplicacao (Singleton).
    """

    __instancia = None

    def __init__(self):
        """Inicializa a conexao com o PostgreSQL utilizando variaveis de ambiente ou valores padrao."""
        if BancoDados.__instancia is not None:
            raise Exception("Esta classe é um Singleton! Utilize BancoDados.get_instancia().")

        self.__conexao = psycopg2.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=os.getenv("DB_PORT", "5432"),
            database=os.getenv("DB_NAME", "gerenciador_projetos"),
            user=os.getenv("DB_USER", "postgres"),
            password=os.getenv("DB_PASSWORD", "postgres")
        )
        # Desativa autocommit para permitir controle manual de transacoes (commit/rollback)
        self.__conexao.autocommit = False

    @staticmethod
    def get_instancia():
        """Retorna a instancia unica da fachada BancoDados."""
        if BancoDados.__instancia is None:
            BancoDados.__instancia = BancoDados()
        return BancoDados.__instancia

    # =========================================================================
    # OPERACOES DE USUARIOS (Tabela usuario: tipo 1 = Gerente, tipo 2 = Integrante)
    # =========================================================================

    def registrar_usuario(self, usuario_objeto):
        """Insere um novo Gerente ou Integrante na tabela 'usuario'."""
        cursor = self.__conexao.cursor()
        try:
            tipo = 1 if usuario_objeto.get_papel() == "Gerente" else 2
            pontos = usuario_objeto.get_pontos_de_esforco() if tipo == 2 else 0

            cursor.execute(
                """
                INSERT INTO usuario (email, nome, senha, pontos_de_esforco, tipo)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (usuario_objeto.get_email(), usuario_objeto.get_nome(), usuario_objeto._Usuario__senha, pontos, tipo)
            )
            self.__conexao.commit()
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    # Alias de compatibilidade para chamadas em camelCase
    registrarUsuario = registrar_usuario

    def buscar_usuario(self, email: str):
        """Busca um usuario pelo e-mail e reconstroi o objeto de dominio (Gerente ou Integrante)."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "SELECT email, nome, senha, pontos_de_esforco, tipo FROM usuario WHERE email = %s",
                (email,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            email_db, nome, senha, pontos, tipo = row
            if tipo == 1:
                return Gerente(nome=nome, email=email_db, senha=senha)
            return Integrante(nome=nome, email=email_db, senha=senha, pontos_de_esforco=pontos)
        finally:
            cursor.close()

    def atualizar_usuario(self, usuario_objeto):
        """Atualiza os pontos de esforco disponiveis de um integrante apos atribuicao ou conclusao de tarefa."""
        cursor = self.__conexao.cursor()
        try:
            pontos = usuario_objeto.get_pontos_de_esforco() if usuario_objeto.get_papel() == "Integrante" else 0
            cursor.execute(
                "UPDATE usuario SET pontos_de_esforco = %s WHERE email = %s",
                (pontos, usuario_objeto.get_email())
            )
            self.__conexao.commit()
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def listar_integrantes_disponiveis(self) -> list:
        """Retorna todos os usuarios cadastrados com o papel de Integrante (tipo = 2)."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute("SELECT email, nome, senha, pontos_de_esforco FROM usuario WHERE tipo = 2")
            return [
                Integrante(nome=nome, email=email, senha=senha, pontos_de_esforco=pontos)
                for email, nome, senha, pontos in cursor.fetchall()
            ]
        finally:
            cursor.close()

    # =========================================================================
    # OPERACOES DE PROJETOS E RELACIONAMENTO N:M (Tabelas projeto e projeto_integrante)
    # =========================================================================

    def registrar_projeto(self, projeto: Projeto) -> int:
        """Grava um novo projeto no banco e atribui o ID gerado (SERIAL) ao objeto."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "INSERT INTO projeto (nome, email_gerente) VALUES (%s, %s) RETURNING id",
                (projeto.get_nome(), projeto.get_gerente().get_email())
            )
            id_projeto = cursor.fetchone()[0]
            projeto.set_id(id_projeto)
            self.__conexao.commit()
            return id_projeto
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def vincular_integrante_projeto(self, id_projeto: int, email_integrante: str):
        """Registra o vinculo muitos-para-muitos entre um projeto e um integrante na tabela 'projeto_integrante'."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO projeto_integrante (id_projeto, email_integrante)
                VALUES (%s, %s)
                ON CONFLICT DO NOTHING
                """,
                (id_projeto, email_integrante)
            )
            self.__conexao.commit()
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def buscar_projeto(self, id_projeto: int) -> Projeto:
        """Carrega um projeto completo pelo ID, incluindo seus integrantes, tarefas e avisos."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute("SELECT id, nome, email_gerente FROM projeto WHERE id = %s", (id_projeto,))
            row = cursor.fetchone()
            if not row:
                return None

            proj_id, nome, email_gerente = row
            gerente = self.buscar_usuario(email_gerente)
            projeto = Projeto(nome, gerente, id_projeto=proj_id)

            # Carrega os e-mails dos integrantes vinculados via tabela associativa N:M
            cursor.execute(
                "SELECT email_integrante FROM projeto_integrante WHERE id_projeto = %s",
                (proj_id,)
            )
            for (email_int,) in cursor.fetchall():
                projeto.adicionar_integrante(email_int)

            # Carrega as tarefas e o mural de avisos associados ao projeto
            for tarefa in self.buscar_tarefas_por_projeto(proj_id):
                projeto.adicionar_tarefa(tarefa)

            for aviso in self.buscar_avisos_por_projeto(projeto):
                projeto.adicionar_aviso(aviso)

            return projeto
        finally:
            cursor.close()

    def buscar_projetos_por_usuario(self, usuario) -> list:
        """Retorna os projetos gerenciados (se Gerente) ou os projetos em que participa (se Integrante)."""
        cursor = self.__conexao.cursor()
        try:
            if usuario.get_papel() == "Gerente":
                cursor.execute("SELECT id FROM projeto WHERE email_gerente = %s", (usuario.get_email(),))
            else:
                cursor.execute(
                    "SELECT id_projeto FROM projeto_integrante WHERE email_integrante = %s",
                    (usuario.get_email(),)
                )

            ids = [row[0] for row in cursor.fetchall()]
            return [self.buscar_projeto(pid) for pid in ids if pid is not None]
        finally:
            cursor.close()

    # =========================================================================
    # OPERACOES DE TAREFAS E DEPENDENCIAS (Tabelas tarefa e txt)
    # =========================================================================

    def registrar_tarefa(self, tarefa: Tarefa, id_projeto: int) -> int:
        """Insere uma nova tarefa vinculada a um projeto e salva seus pre-requisitos na tabela 'txt'."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO tarefa (titulo, carga, estimativa, status, realizador, id_projeto)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    tarefa.get_titulo(),
                    tarefa.get_carga(),
                    tarefa.get_estimativa(),
                    tarefa.get_status(),
                    tarefa.get_realizador(),
                    id_projeto
                )
            )
            id_tarefa = cursor.fetchone()[0]
            tarefa.set_id(id_tarefa)

            # Grava os pre-requisitos na tabela associativa Tarefa x Tarefa (txt)
            for req in tarefa.get_pre_requisitos():
                if req.get_id():
                    cursor.execute(
                        "INSERT INTO txt (tar_id, req_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        (id_tarefa, req.get_id())
                    )

            self.__conexao.commit()
            return id_tarefa
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def atualizar_tarefa(self, tarefa: Tarefa):
        """Atualiza status, realizador e eventuais novas dependencias de uma tarefa existente."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "UPDATE tarefa SET status = %s, realizador = %s WHERE id = %s",
                (tarefa.get_status(), tarefa.get_realizador(), tarefa.get_id())
            )
            for req in tarefa.get_pre_requisitos():
                if req.get_id():
                    cursor.execute(
                        "INSERT INTO txt (tar_id, req_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                        (tarefa.get_id(), req.get_id())
                    )
            self.__conexao.commit()
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def buscar_tarefa(self, id_tarefa: int) -> Tarefa:
        """Busca uma tarefa especifica pelo seu ID reconstruindo tambem suas dependencias."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute("SELECT id_projeto FROM tarefa WHERE id = %s", (id_tarefa,))
            row = cursor.fetchone()
            if not row:
                return None
            tarefas_proj = self.buscar_tarefas_por_projeto(row[0])
            for t in tarefas_proj:
                if t.get_id() == id_tarefa:
                    return t
            return None
        finally:
            cursor.close()

    def buscar_todas_tarefas(self) -> list:
        """Retorna todas as tarefas cadastradas em todos os projetos."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute("SELECT DISTINCT id_projeto FROM tarefa")
            todas = []
            for (id_proj,) in cursor.fetchall():
                todas.extend(self.buscar_tarefas_por_projeto(id_proj))
            return todas
        finally:
            cursor.close()

    def buscar_tarefas_por_projeto(self, id_projeto: int) -> list:
        """Carrega todas as tarefas de um projeto e reconstroi o grafo de dependencias via tabela 'txt'."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "SELECT id, titulo, carga, estimativa, status, realizador FROM tarefa WHERE id_projeto = %s ORDER BY id",
                (id_projeto,)
            )
            mapa_tarefas = {}
            for tid, titulo, carga, est, status, realizador in cursor.fetchall():
                t = Tarefa(titulo, carga, est, realizador=realizador, id_tarefa=tid)
                t.atualizar_status(status)
                mapa_tarefas[tid] = t

            # Associa os objetos de pre-requisito a partir da tabela associativa 'txt'
            for tid, tarefa_obj in mapa_tarefas.items():
                cursor.execute("SELECT req_id FROM txt WHERE tar_id = %s", (tid,))
                for (req_id,) in cursor.fetchall():
                    if req_id in mapa_tarefas:
                        tarefa_obj.adicionar_pre_requisitos(mapa_tarefas[req_id])

            return list(mapa_tarefas.values())
        finally:
            cursor.close()

    # =========================================================================
    # OPERACOES DE RELATORIOS DE CONCLUSAO (Tabela relatorio)
    # =========================================================================

    def registrar_relatorio(self, titulo: str, texto: str, id_tarefa: int, email_integrante: str, data: str) -> int:
        """Persiste o relatorio obrigatorio enviado pelo integrante ao concluir uma tarefa."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO relatorio (titulo, texto, id_tarefa, email_integrante, data)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (titulo, texto, id_tarefa, email_integrante, data)
            )
            id_rel = cursor.fetchone()[0]
            self.__conexao.commit()
            return id_rel
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    # =========================================================================
    # OPERACOES DO MURAL DE AVISOS (Tabela aviso - Historia de Usuario 1)
    # =========================================================================

    # =========================================================================
    # OPERACOES DO MURAL DE AVISOS (Tabela aviso - Historia de Usuario 1)
    # =========================================================================

    def registrar_aviso(self, aviso: Aviso) -> int:
        """Grava um novo comunicado do gerente no mural de avisos do projeto."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO aviso (titulo, texto, data, email_gerente, id_projeto)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    aviso.get_titulo(),
                    aviso.get_texto(),
                    aviso.get_data(),
                    aviso.get_gerente().get_email(),
                    aviso.get_projeto().get_id()
                )
            )
            id_aviso = cursor.fetchone()[0]
            aviso.set_id(id_aviso)
            self.__conexao.commit()
            return id_aviso
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def buscar_aviso(self, id_aviso: int) -> Aviso:
        """Busca um aviso especifico pelo seu ID no PostgreSQL."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "SELECT id, titulo, texto, data, email_gerente, id_projeto FROM aviso WHERE id = %s",
                (id_aviso,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            aid, titulo, texto, data, email_gerente, id_projeto = row
            gerente = self.buscar_usuario(email_gerente)
            projeto = self.buscar_projeto(id_projeto)
            return Aviso(id=aid, titulo=titulo, texto=texto, data=data, gerente=gerente, projeto=projeto)
        finally:
            cursor.close()

    def atualizar_aviso(self, aviso: Aviso):
        """Atualiza o titulo e o texto de um aviso existente no PostgreSQL."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "UPDATE aviso SET titulo = %s, texto = %s WHERE id = %s",
                (aviso.get_titulo(), aviso.get_texto(), aviso.get_id())
            )
            self.__conexao.commit()
        except Exception as e:
            self.__conexao.rollback()
            raise e
        finally:
            cursor.close()

    def buscar_avisos_por_projeto(self, projeto: Projeto) -> list:
        """Retorna os avisos publicados em um projeto ordenados do mais recente para o mais antigo."""
        cursor = self.__conexao.cursor()
        try:
            cursor.execute(
                "SELECT id, titulo, texto, data, email_gerente FROM aviso WHERE id_projeto = %s ORDER BY id DESC",
                (projeto.get_id(),)
            )
            avisos = []
            for aid, titulo, texto, data, email_gerente in cursor.fetchall():
                gerente = self.buscar_usuario(email_gerente)
                avisos.append(
                    Aviso(id=aid, titulo=titulo, texto=texto, data=data, gerente=gerente, projeto=projeto)
                )
            return avisos
        finally:
            cursor.close()