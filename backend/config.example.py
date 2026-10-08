
from sqlalchemy.engine import URL


class Config:

    # Replace with your own Flask secret key
    SECRET_KEY = "YOUR_SECRET_KEY_HERE"

    # MySQL database connection
    SQLALCHEMY_DATABASE_URI = URL.create(
        drivername="mysql+pymysql",
        username="root",
        password="YOUR_MYSQL_PASSWORD",
        host="127.0.0.1",
        port=3306,
        database="wastesnap"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False
