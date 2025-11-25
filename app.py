from flask import Flask, render_template, request, redirect, url_for, g
import sqlite3

app = Flask(__name__)

# Rota principal da aplicação
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(
            app.config.get('DATABASE', 'finance.db'),
            detect_types=sqlite3.PARSE_DECLTYPES
        )
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    with app.open_resource('schema.sql', mode='r') as f:
        db.cursor().executescript(f.read())
    db.commit()

@app.route('/')
def index():
    db = get_db()
    transacoes = db.execute('''
        SELECT t.descricao, t.valor, t.tipo, COALESCE(c.nome, 'N/A') as contato_nome
        FROM transacoes t
        LEFT JOIN contatos c ON t.contato_id = c.id
        ORDER BY t.data DESC
    ''').fetchall()

    ganhos = sum(t['valor'] for t in transacoes if t['tipo'] == 'Ganho')
    gastos = sum(t['valor'] for t in transacoes if t['tipo'] == 'Gasto')
    saldo = ganhos - gastos

    contatos = db.execute('SELECT * FROM contatos ORDER BY nome').fetchall()

    return render_template('index.html', transacoes=transacoes, ganhos=ganhos, gastos=gastos, saldo=saldo, contatos=contatos)

@app.route('/add_transacao', methods=['POST'])
def add_transacao():
    descricao = request.form['descricao']
    valor_str = request.form['valor']
    tipo = request.form['tipo']
    contato_id = request.form['contato_id'] if request.form['contato_id'] else None

    # Validação do valor
    try:
        valor = float(valor_str)
    except ValueError:
        # Lidar com o erro, talvez com uma mensagem flash
        # Por enquanto, apenas redireciona de volta para a página inicial
        return redirect(url_for('index'))

    db = get_db()
    db.execute(
        'INSERT INTO transacoes (descricao, valor, tipo, contato_id) VALUES (?, ?, ?, ?)',
        (descricao, valor, tipo, contato_id)
    )
    db.commit()
    return redirect(url_for('index'))

@app.route('/contatos')
def contatos():
    db = get_db()
    contatos = db.execute('SELECT * FROM contatos ORDER BY nome').fetchall()
    return render_template('contatos.html', contatos=contatos)

@app.route('/contato/<int:contato_id>')
def detalhe_contato(contato_id):
    db = get_db()
    contato = db.execute('SELECT * FROM contatos WHERE id = ?', (contato_id,)).fetchone()
    transacoes_contato = db.execute(
        'SELECT * FROM transacoes WHERE contato_id = ? ORDER BY data DESC',
        (contato_id,)
    ).fetchall()

    ganhos = sum(t['valor'] for t in transacoes_contato if t['tipo'] == 'Ganho')
    gastos = sum(t['valor'] for t in transacoes_contato if t['tipo'] == 'Gasto')
    saldo_contato = ganhos - gastos

    return render_template(
        'detalhe_contato.html',
        contato=contato,
        transacoes_contato=transacoes_contato,
        saldo_contato=saldo_contato
    )

@app.route('/abater_saldo/<int:contato_id>', methods=['POST'])
def abater_saldo(contato_id):
    db = get_db()
    contato = db.execute('SELECT * FROM contatos WHERE id = ?', (contato_id,)).fetchone()
    transacoes_contato = db.execute('SELECT * FROM transacoes WHERE contato_id = ?', (contato_id,)).fetchall()

    ganhos = sum(t['valor'] for t in transacoes_contato if t['tipo'] == 'Ganho')
    gastos = sum(t['valor'] for t in transacoes_contato if t['tipo'] == 'Gasto')
    saldo = ganhos - gastos

    if saldo > 0:
        # Se recebi mais do que paguei, eu devo a diferença. O acerto é um "Gasto".
        tipo_acerto = 'Gasto'
        valor_acerto = saldo
    elif saldo < 0:
        # Se paguei mais do que recebi, ele me deve a diferença. O acerto é um "Ganho".
        tipo_acerto = 'Ganho'
        valor_acerto = abs(saldo)
    else:
        # Saldo já é zero, não faz nada.
        return redirect(url_for('detalhe_contato', contato_id=contato_id))

    descricao_acerto = f"Acerto de saldo com {contato['nome']}"
    db.execute(
        'INSERT INTO transacoes (descricao, valor, tipo, contato_id) VALUES (?, ?, ?, ?)',
        (descricao_acerto, valor_acerto, tipo_acerto, contato_id)
    )
    db.commit()
    return redirect(url_for('detalhe_contato', contato_id=contato_id))

@app.route('/add_contato', methods=['POST'])
def add_contato():
    nome = request.form['nome']
    tipo = request.form['tipo']

    db = get_db()
    db.execute('INSERT INTO contatos (nome, tipo) VALUES (?, ?)', (nome, tipo))
    db.commit()
    return redirect(url_for('contatos'))

if __name__ == '__main__':
    app.run(debug=True)
