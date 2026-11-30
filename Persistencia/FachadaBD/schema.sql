CREATE TABLE IF NOT EXISTS usuario (
    email VARCHAR(255) PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    senha VARCHAR(255) NOT NULL,
    pontos_de_esforco INTEGER DEFAULT 0,
    tipo INTEGER NOT NULL CHECK (tipo IN (1, 2)) -- 1: Gerente, 2: Integrante
);

CREATE TABLE IF NOT EXISTS projeto (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(255) NOT NULL,
    email_gerente VARCHAR(255) NOT NULL REFERENCES usuario(email) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS projeto_integrante (
    id_projeto INTEGER NOT NULL REFERENCES projeto(id) ON DELETE CASCADE,
    email_integrante VARCHAR(255) NOT NULL REFERENCES usuario(email) ON DELETE CASCADE,
    PRIMARY KEY (id_projeto, email_integrante)
);

CREATE TABLE IF NOT EXISTS tarefa (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    carga INTEGER NOT NULL,
    estimativa VARCHAR(100) NOT NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'Pendente',
    realizador VARCHAR(255) REFERENCES usuario(email) ON DELETE SET NULL,
    id_projeto INTEGER NOT NULL REFERENCES projeto(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS txt (
    tar_id INTEGER NOT NULL REFERENCES tarefa(id) ON DELETE CASCADE,
    req_id INTEGER NOT NULL REFERENCES tarefa(id) ON DELETE CASCADE,
    PRIMARY KEY (tar_id, req_id),
    CHECK (tar_id <> req_id)
);

CREATE TABLE IF NOT EXISTS relatorio (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL DEFAULT '',
    texto TEXT NOT NULL,
    id_tarefa INTEGER NOT NULL REFERENCES tarefa(id) ON DELETE CASCADE,
    email_integrante VARCHAR(255) REFERENCES usuario(email) ON DELETE SET NULL,
    data VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS aviso (
    id SERIAL PRIMARY KEY,
    titulo VARCHAR(255) NOT NULL,
    texto TEXT NOT NULL,
    data VARCHAR(50) NOT NULL,
    email_gerente VARCHAR(255) NOT NULL REFERENCES usuario(email) ON DELETE RESTRICT,
    id_projeto INTEGER NOT NULL REFERENCES projeto(id) ON DELETE CASCADE
);