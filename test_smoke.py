from app import app, mysql

with app.app_context():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM users WHERE email=%s", ("test@svp.com",))
    if not cur.fetchone():
        cur.execute("INSERT INTO users(name,email,password) VALUES(%s,%s,%s)", ("Test User","test@svp.com","testpass"))
        mysql.connection.commit()

with app.test_client() as c:
    # login
    r = c.post('/', data={'email':'test@svp.com','password':'testpass'}, follow_redirects=True)
    print('login status', r.status_code)

    # send message
    r2 = c.post('/ask', json={'message':'what are the fees'}, headers={'Content-Type':'application/json'})
    print('ask status', r2.status_code)
    try:
        print('response json:', r2.get_json())
    except Exception as e:
        print('no json', e)
