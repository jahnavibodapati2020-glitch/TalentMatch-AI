
import os
from contextlib import contextmanager

import mysql.connector
from config import Config


def get_db_connection():
    connection_settings = {
        "host": Config.DB_HOST,
        "port": Config.DB_PORT,
        "user": Config.DB_USER,
        "password": Config.DB_PASSWORD,
        "database": Config.DB_NAME,
        "use_pure": True
    }

    if Config.DB_HOST not in ("localhost", "127.0.0.1"):
        print("Current directory:", os.getcwd())
        print("Config directory:", os.path.dirname(__file__))
        print("Certificate path:", Config.DB_SSL_CA)
        print("Backend files:", os.listdir(os.path.dirname(__file__)))

        if not os.path.isfile(Config.DB_SSL_CA):
            raise FileNotFoundError(
                f"SSL certificate not found: {Config.DB_SSL_CA}"
            )

        connection_settings.update({
            "ssl_ca": Config.DB_SSL_CA,
            "ssl_verify_cert": True
        })

    return mysql.connector.connect(**connection_settings)


@contextmanager
def database_cursor(dictionary=False):
    connection = get_db_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=dictionary)
        yield connection, cursor
    finally:
        if cursor is not None:
            cursor.close()
        connection.close()
