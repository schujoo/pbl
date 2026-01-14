from flask import Flask, request, render_template, redirect, url_for, session, make_response
from werkzeug.security import generate_password_hash as gph, check_password_hash as cph
from datetime import timedelta
import mysql.connector
import secrets
import html

app = Flask(__name__)


app.secret_key = secrets.token_urlsafe(16)
app.permanent_session_lifetime = timedelta(minutes=60)
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,  
    SESSION_COOKIE_SAMESITE='Lax', 
)

def get_db():
    return mysql.connector.connect(
        host='localhost',
        user='root',
        password='',
        database='travel_db'
    )

@app.after_request
def add_security_headers(response):
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    return response

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == "GET":
        session.clear() 
        msg = request.args.get("msg")
        return render_template("login.html", msg=msg)
    
    email = request.form.get("email")
    passwd = request.form.get("passwd")
    
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT password, email, admin FROM users WHERE email=%s", (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user:
        return render_template("login.html", msg="メールアドレスが間違っています")

    if cph(user['password'], passwd):
        session['email'] = user['email']
        session['admin'] = 1 if user['admin'] == 1 else 0
        session.permanent = True
        return redirect(url_for('home'))
    else:
        return render_template("login.html", msg="パスワードが間違っています")

@app.route("/register", methods=["POST"])
def register():
    email = request.form.get("email")
    passwd = request.form.get("passwd")
    hashed_passwd = gph(passwd)
    
    try:
        con = get_db()
        cur = con.cursor()
        sql = "INSERT INTO users (email, password, admin) VALUES (%s, %s, %s)"
        cur.execute(sql, (email, hashed_passwd, 0))
        con.commit()
        con.close()
        return redirect(url_for("login", msg="登録が完了しました。"))
    except mysql.connector.Error:
        return render_template("login.html", msg="このメールアドレスは既に登録されています。")

@app.route('/home')
def home():
    if "email" in session:
        email = html.escape(session["email"])
        admin_link = '<a href="/admin">ユーザ情報一覧</a>' if session.get("admin") == 1 else ""
        return render_template("index.html", email=email, admin=admin_link)
    return redirect(url_for('login'))

@app.route("/search", methods=["POST"])
def search():
    if "email" not in session:
        return redirect(url_for('login'))

    prefecture = request.form.get("prefecture")
    category = request.form.get("category")

    con = get_db()
    cur = con.cursor(dictionary=True)
    query = "SELECT plan_content, map_url, image_url FROM travel_plans WHERE prefecture = %s AND category = %s"
    cur.execute(query, (prefecture, category))
    result = cur.fetchone()
    cur.close()
    con.close()

    if result:
        plan = result['plan_content']
        map_url = result['map_url']
        image_url = result['image_url']
    else:
        plan = "該当するプランがデータベースに見つかりませんでした。"
        map_url = ""
        image_url = ""
    
    email = html.escape(session["email"])
    admin_link = '<a href="/admin">ユーザ情報一覧</a>' if session.get("admin") == 1 else ""

    return render_template("index.html", 
                           email=email, 
                           admin=admin_link, 
                           prefecture=prefecture, 
                           category=category, 
                           plan=plan,
                           map_url=map_url,
                           image_url=image_url)

if __name__ == '__main__':
    app.run(debug=False)