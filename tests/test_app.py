import os
import tempfile
import pytest
from app import app, get_db, init_db

@pytest.fixture
def client():
    # Cria um arquivo de banco de dados temporário para os testes
    db_fd, db_path = tempfile.mkstemp()
    app.config['DATABASE'] = db_path
    app.config['TESTING'] = True

    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client

    # Fecha e remove o banco de dados temporário
    os.close(db_fd)
    os.unlink(db_path)

def test_index_page(client):
    """Testa se a página inicial carrega corretamente."""
    rv = client.get('/')
    assert rv.status_code == 200
    assert "Balanço Financeiro" in rv.data.decode('utf-8')

def test_contatos_page(client):
    """Testa se a página de contatos carrega."""
    rv = client.get('/contatos')
    assert rv.status_code == 200
    assert "Gerenciar Contatos" in rv.data.decode('utf-8')

def test_add_contato(client):
    """Testa a adição de um novo contato."""
    # Adiciona um novo contato via POST
    rv = client.post('/add_contato', data={'nome': 'Cliente Teste', 'tipo': 'Cliente'}, follow_redirects=True)
    assert rv.status_code == 200
    # Verifica se o novo contato aparece na página de contatos
    assert "Cliente Teste" in rv.data.decode('utf-8')

def test_add_transacao_e_balanco(client):
    """Testa adicionar uma transação e se o balanço é atualizado."""
    # Primeiro, adiciona um contato para associar a transação
    client.post('/add_contato', data={'nome': 'Fornecedor X', 'tipo': 'Fornecedor'})

    # Adiciona uma transação de gasto
    client.post('/add_transacao', data={
        'descricao': 'Compra de Equipamento',
        'valor': '150.50',
        'tipo': 'Gasto',
        'contato_id': '1'
    }, follow_redirects=True)

    # Adiciona uma transação de ganho
    client.post('/add_transacao', data={
        'descricao': 'Venda de Serviço',
        'valor': '300.00',
        'tipo': 'Ganho',
        'contato_id': ''
    }, follow_redirects=True)

    # Verifica a página inicial para ver se o balanço reflete as novas transações
    rv = client.get('/')
    response_data = rv.data.decode('utf-8')
    assert rv.status_code == 200
    assert "Total de Ganhos" in response_data
    assert "300.00" in response_data
    assert "Total de Gastos" in response_data
    assert "150.50" in response_data
    assert "Saldo Final" in response_data
    assert "149.50" in response_data
    assert "Compra de Equipamento" in response_data
