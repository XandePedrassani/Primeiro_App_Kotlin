-- Tabela de Contatos (Fornecedores e Clientes)
CREATE TABLE IF NOT EXISTS contatos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    tipo TEXT NOT NULL -- 'Fornecedor' ou 'Cliente'
);

-- Tabela de Transações (Ganhos e Gastos)
CREATE TABLE IF NOT EXISTS transacoes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    descricao TEXT NOT NULL,
    valor REAL NOT NULL,
    tipo TEXT NOT NULL, -- 'Ganho' ou 'Gasto'
    contato_id INTEGER,
    data TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (contato_id) REFERENCES contatos(id)
);
