import os
import mysql.connector

def get_connection():
    host = os.getenv("DB_HOST", "localhost")
    user = os.getenv("DB_USER", "root")
    database = os.getenv("DB_NAME", "nidaa1")
    env_password = os.getenv("DB_PASSWORD")
    passwords = [env_password] if env_password is not None else ["1234", ""]

    last_err = None
    for pwd in passwords:
        try:
            return mysql.connector.connect(
                host=host,
                user=user,
                password=pwd,
                database=database,
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
                use_unicode=True
            )
        except mysql.connector.Error as e:
            if e.errno == 1045:
                last_err = e
                continue
            raise
    raise last_err


if __name__ == "__main__":
    try:
        conn = get_connection()
        print("تم الاتصال بـ nidaa1 بنجاح ")
        conn.close()
    except Exception as e:
        print("في خطأ:", e)