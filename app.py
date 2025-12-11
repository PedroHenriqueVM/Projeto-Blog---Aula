from flask import Flask, render_template, request, redirect, flash, session
from db import *
import mysql.connector
import os
from werkzeug.security import generate_password_hash, check_password_hash
from config import *

#Acessar as variáveis
secret_key = SECRET_KEY   # variáveis do arquivo config.py
usuario_admin = USUARIO_ADMIN  # variáveis do arquivo config.py
senha_admin = SENHA_ADMIN   # variáveis do arquivo config.py

# Informa o tipo de app
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(app.root_path, 'static/uploads')
app.secret_key = secret_key # chave secreta  

# Configurar pasta de upload
app.config['UPLOAD_FOLDER'] = "static/uploads"

# Rpta Página Inicial
@app.route('/')
def index():
    postagens = listar_post()
    return render_template('index.html', postagens=postagens)


#Rota do form de postagem
@app.route('/novopost', methods=['GET','POST'])
def novopost():
    if request.method == 'GET':
        return redirect('/')
    else:
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()
        idUsuario = session['idUsuario']

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect('/')

        post = adicionar_post(titulo, conteudo, idUsuario)
        if post:
            flash("Post realizado com sucesso")
        else:
            flash("ERRO! Falha ao postar!")

        # Encaminhar para a rota da página inicial
        return redirect('/') # FORÇAR PARA O ERRO 500
    
# Rota para editar posts
@app.route('/editarpost/<int:idPost>', methods=['GET', 'POST'])
def editarpost(idPost):
    if 'user' not in session or 'admin' in session:
        return redirect('/')
    
    # Checar a autoria da postagem
    with conectar() as conexao:
        cursor = conexao.cursor(dictionary=True)
        cursor.execute(f"SELECT idUsuario FROM post WHERE idPost = {idPost}")
        autor = cursor.fetchone()
        if not autor or autor['idUsuario'] != session['idUsuario']:
            print("Tentativa de acessar postagem de outra autoria")
            return redirect('/')

    if request.method == "GET":
        try:
            with conectar() as conexao:
                cursor = conexao.cursor(dictionary=True) # Função que vai executar oq for preciso no Banco de Dados. Ex: "Copilot"
                cursor.execute(f"SELECT * FROM post WHERE idPost = {idPost}")
                post = cursor.fetchone()
                postagens = listar_post()
                return render_template('index.html', postagens=postagens, post=post)
        except mysql.connector.Error as erro:
            print(f"ERRO DE BD! Erro: {erro}")
            flash("Houve um erro! Tente mais tarde!")
            return redirect('/')
    # Gravar os dados alterados
    if request.method == "POST":
        # Pegando informações do formulário
        titulo = request.form['titulo'].strip()
        conteudo = request.form['conteudo'].strip()

        if not titulo or not conteudo:
            flash("Preencha todos os campos!")
            return redirect(f'/editarpost/{idPost}')

        sucesso = atualizar_post(titulo, conteudo, idPost)

        if sucesso:
            flash("Post alterado com sucesso!")
        else:
            flash("Falha ao alterar o post! Tente mais tarde")
        return redirect('/')

# Rota para excluir post
@app.route('/excluirpost/<int:idPost>')
def excluirpost(idPost):
    if not session:
        print("Usuário não autorizado acessando rota excluir!!")
        return redirect("/")
    
    try:
        with conectar() as conexao:
            cursor = conexao.cursor(dictionary=True)
            
            # Se não for admin, verifica se é dono do post
            if "admin" not in session:
                cursor.execute("SELECT idUsuario FROM post WHERE idPost = %s", (idPost,))
                autor_post = cursor.fetchone()

                if not autor_post or autor_post['idUsuario'] != session.get('idUsuario'):
                    print("Tentativa de exclusão inválida!")
                    return redirect('/')
            
            # Se for admin ou dono do post, exclui
            cursor.execute("DELETE FROM post WHERE idPost = %s", (idPost,))
            conexao.commit()
            flash("Post excluído com sucesso!")

            if 'admin' in session:
                return redirect('/dashboard')
            else:
                return redirect('/')
            
    except mysql.connector.Error as erro:
        conexao.rollback()
        print(f"ERRO DE BD! Erro: {erro}") 
        flash("Ops! Tente mais tarde!")
        return redirect('/')

# Rota para o login
@app.route('/login', methods= ['GET', 'POST'])
def login():
    if request.method == "GET":
        return render_template('login.html')
    elif request.method == "POST":
        usuario = request.form['user'].lower().strip()
        senha = request.form['senha'].strip()

        if not usuario or not senha:
            flash("Preencha todos os campos!")
            return redirect('/login')
        
        # Primeiro: verificamos se o usuário é o ADMIN
        if usuario == usuario_admin and senha == senha_admin:
            session['admin'] = True
            return redirect('/dashboard')
        
        # Segundo: verificar se é um usuário cadastrado
        resultado, usuario_encontrado = verificar_usuario(usuario, senha)
        if resultado:
            # Usuário Bloqueado pelo ADM
            if usuario_encontrado['ativo'] == 0:
                flash("Usuário BLOQUEADO!! Fale com o ADM!")
                return redirect('/login')
            
            # Usuário com senha resetada
            if usuario_encontrado['senha'] == '1234':
                session['idUsuario'] = usuario_encontrado['idUsuario']
                return render_template("nova_senha.html")

            session['idUsuario'] = usuario_encontrado['idUsuario']
            session['user'] = usuario_encontrado['user']
            session['foto'] = usuario_encontrado['foto']
            return redirect('/')
        
        # Terceiro: Nenhum usuário ou ADMIN foram encontrados:
        else:
            flash("Usuário ou senha estão incorretos!")
            return redirect('/login')   
        


# Área do(a) ADM
@app.route('/dashboard')
def dashboard():
    # Bloqueio para acessos individuos
    if not session or "admin" not in session:
        return redirect('/')
    
    usuarios = listar_usuarios()
    posts = listar_post()
    total_posts, total_usuarios = totais()
    return render_template('dashboard.html', posts=posts, usuarios=usuarios, total_posts=total_posts, total_usuarios=total_usuarios)

# Rota do Logout
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# Rota para cadastro de usuários
@app.route('/cadastro', methods = ['GET', 'POST'])
def cadastro():
    if request.method == 'GET':
        return render_template('cadastro.html')
    elif request.method == 'POST':
        nome = request.form['nome'].strip()
        usuario = request.form['user'].lower() .strip()
        senha = request.form['senha'].strip()

        if not nome or not usuario or not senha:
            flash('Preencha todos os campos!')
            return redirect('/cadastro')
        
        senha_hash = generate_password_hash(senha)

        foto = 'placeholder.jpg' # Foto padrão de perfil
        resultado, erro = adicionar_usuario(nome,usuario,senha_hash, foto)

        if resultado:
            flash("Usuário cadastrado com sucesso!")
            return redirect('/login')
        else:
            if erro.errno == 1062:
                flash("Esse nome de usuário já está cadastrado! Tente outro")
            else:
                flash("Erro ao cadastrar! Procure o suporte")
            return redirect('/cadastro')


# Rota para editar status 
@app.route('/usuario/status/<int:idUsuario>')
def status_usuario(idUsuario):
    if not session:
        return redirect('/')
    
    sucesso = alterar_status(idUsuario)

    if sucesso:
        flash('Status alterado com sucesso!')
    else:
        flash("Erro na alteração do status!")

    return redirect('/dashboard')

# Rota para excluir usuarios
@app.route('/usuario/excluir/<int:idUsuario>')
def excluir_usuario(idUsuario):
    if 'admin' not in session:
        return redirect('/')
    
    sucesso = delete_usuario(idUsuario)

    if sucesso:
        flash("Usuário excluído com sucesso!")
    else:
        flash("Erro na exclusão do usuário!")

    return redirect('/dashboard')

# Rota para resetar senha
@app.route('/usuario/reset/<int:idUsuario>')
def reset(idUsuario):
    if 'admin' not in session:
        return redirect('/')
    
    sucesso = reset_senha(idUsuario)

    if sucesso:
        flash("Senha resetada com sucesso!")
    else:
        flash("Falha ao resetar senha!")
    return redirect('/dashboard')

# Rota para salvar a nova senha
@app.route('/usuario/novasenha', methods=['GET','POST'])
def novasenha():
    if 'idUsuario' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        return render_template('nova_senha.html')
    
    if request.method == 'POST':
        senha = request.form['senha']
        confirmacao = request.form['confirmacao'].strip()

        if not senha or not confirmacao:
            flash("Preencha corretamente a senha!")
            return render_template('nova_senha.html')
        if senha != confirmacao:
            flash('As senhas não são iguais!')
            return render_template('nova_senha.html')
        if senha == '1234':
            flash('A senha precisa ser alterada!')
            return render_template('nova_senha.html')
        
        senha_hash = generate_password_hash(senha)
        idUsuario = session['idUsuario']
        sucesso = alterar_senha(senha_hash, idUsuario)
        if sucesso:
            flash("Senha alterada com sucesso!")
            if 'user' in session:
                return redirect('/perfil')
            
            return redirect('/login')
        else:
            flash("Erro no cadastro da nova senha!")
            return render_template('nova_senha.html')
        
# Rota do Perfil
@app.route('/perfil', methods=['GET', 'POST'])
def perfil():
    if'user' not in session:
        return redirect('/')
    
    if request.method == 'GET':
        lista_usuarios = listar_usuarios()
        usuario = None
        for u in lista_usuarios:
            if u['idUsuario'] == session['idUsuario']:
                usuario = u
                break

        return render_template('perfil.html', nome=usuario['nome'], user=usuario['user'], foto=usuario['foto'])
    
    if request.method =='POST':
        nome = request.form['nome'].strip()
        user = request.form['user'].strip()
        foto = request.files['foto']
        idUsuario = session['idUsuario']
        nome_foto = ""

        if not nome or not user:
            flash("Os campos NOME e USER não podem estar vazios!!")
            return redirect('/perfil')
        if foto:
            if foto.filename == '':
                flash("Arquivo inválido!")
                return redirect('/perfil')
            extensao = foto.filename.rsplit('.', 1)[-1].lower()
            if extensao not in ('png', 'jpg', 'webp'):
                flash("Extensão de imagem inválida!")
                return redirect('/perfil')
            if len(foto.read()) > 2 * 1024 * 1024:
                flash("Arquivo com tamanho grande! Selecione outra imagem menor de 2mb!")
                return redirect('/perfil')
            
            foto.seek(0)
            nome_foto = f"{idUsuario}.{extensao}"
        
        sucesso = editar_perfil(nome, user, nome_foto, idUsuario)
        if sucesso:
            if foto:
                caminho_completo = os.path.join(app.config['UPLOAD_FOLDER'], nome_foto)
                foto.save(caminho_completo)
                session['foto'] = nome_foto
            flash("Dados alterados com sucesso!")
        else:
            flash("Erro ao alterar os dados!")
        return redirect('/perfil')

# ERRO 404 - Página não encontrada
@app.errorhandler(404)
def pagina_nao_encontrada(error):
    return render_template('erro404.html'), 404

# ERRO 500 - Erros internos no servidor
@app.errorhandler(500)
def erro_interno(error):
    return render_template('erro500.html')

# Sempre no final do arquivo
if __name__ == "__main__":
    app.run(debug=True)