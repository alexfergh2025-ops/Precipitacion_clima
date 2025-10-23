import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-key-clima-ml-2025-secure'
    MYSQL_HOST = 'localhost'
    MYSQL_USER = 'root'
    MYSQL_PASSWORD = ''  # Tu password
    MYSQL_DB = 'clima'