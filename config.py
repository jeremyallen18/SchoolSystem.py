import pymysql

def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",       # tu usuario MySQL
        password="12345678",       # tu contraseña MySQL
        db="sistema_universitario",
        port=3307,
        cursorclass=pymysql.cursors.DictCursor
    )
