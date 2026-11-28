from datetime import datetime
from typing import Any, Optional
from psycopg2.pool import SimpleConnectionPool
from config.dbconfig import POOL_CONFIG, PG_DB_CONFIG
from psycopg2.extras import DictCursor
import json

class UserDAO:
    def __init__(self) -> None:
        #Connection pools serve to create several connections to the DB
        #This makes the app faster because creating connections is
        #expensive. With the pool, you recycle existing connections
        self.pool = SimpleConnectionPool(POOL_CONFIG["minconn"],
                                         POOL_CONFIG["maxconn"],
                                         **PG_DB_CONFIG)

    def create_user(self, username, password):
        conn = self.pool.getconn()
        try:
            cur = conn.cursor()
            query = """
            INSERT INTO users (username, password)
            VALUES (%s, %s)
            RETURNING user_id"""

            cur.execute(query, (username, password))
            user_id = cur.fetchone()[0] #type: ignore
            
            conn.commit()
            return {"user_id": user_id, "username": username}
        finally:
            self.pool.putconn(conn)
            cur.close()

    def get_user_by_username(self, username):
        conn = self.pool.getconn()
        try:
            cur = conn.cursor()
            query = """
            SELECT user_id, username, password
            FROM users
            WHERE username = %s"""

            cur.execute(query, (username,))
            result = cur.fetchone()

            if not result:
                return None
            return {"user_id": result[0], "username": result[1], "password": result[2]}
        finally:
            self.pool.putconn(conn)
            cur.close()
    