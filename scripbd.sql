DROP DATABASE IF EXISTS blog_vasconcelos;

CREATE DATABASE blog_vasconcelos;

USE blog_vasconcelos;

CREATE TABLE usuario (
    idUsuario INT PRIMARY KEY AUTO_INCREMENT,
    nome VARCHAR(60) NOT NULL,
    user VARCHAR(15) NOT NULL UNIQUE,
    senha VARCHAR(500) NOT NULL,
    foto VARCHAR(100),
    dataCadastro TIMESTAMP DEFAULT CURRENT_TIMESTAMP, 
    ativo BOOLEAN NOT NULL DEFAULT 1
);

CREATE TABLE post (
    idPost INT PRIMARY KEY AUTO_INCREMENT,
    titulo VARCHAR(50) NOT NULL,
    conteudo TEXT,
    dataPost TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    idUsuario INT,
    FOREIGN KEY (idUsuario) REFERENCES usuario (idUsuario) ON DELETE CASCADE
);

CREATE VIEW vw_total_posts AS 
SELECT COUNT(*) AS total_posts
FROM post p 
JOIN usuario u ON p.idUsuario = u.idUsuario
WHERE u.ativo = 1;

CREATE VIEW vw_usuarios AS 
SELECT COUNT(*) AS total_usuarios
FROM usuario
WHERE ativo = 1;

-- -- Cadastrar um uusário Teste:
-- INSERT INTO usuario (nome,user,senha) VALUES ("Teste", "Teste", "Teste");

-- -- Para zerar a tabela POST:
-- TRUNCATE post

-- Verifique se a tabela usuario tem a coluna 'nivel'
ALTER TABLE usuario ADD COLUMN IF NOT EXISTS nivel ENUM('admin', 'usuario') DEFAULT 'usuario';

-- Insira um usuário admin (senha: admin123)
INSERT INTO usuario (nome, user, senha, nivel) VALUES 
('Administrador', 'admin', 'admin123', 'admin')
ON DUPLICATE KEY UPDATE nome='Administrador', nivel='admin';

<p>{{ post.dataPost }}</p>

