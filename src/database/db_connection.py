"""PostgreSQL database connection pool management"""

import psycopg2
from psycopg2 import pool
import os
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class DatabaseConnection:
    """PostgreSQL database connection pool"""

    def __init__(self):
        """Initialize connection pool with environment variables"""
        try:
            self.connection_pool = psycopg2.pool.SimpleConnectionPool(
                1,  # minimum connections
                20,  # maximum connections
                host=os.getenv('DB_HOST', 'localhost'),
                port=os.getenv('DB_PORT', '5432'),
                database=os.getenv('DB_NAME', 'crypto_data'),
                user=os.getenv('DB_USER', 'crypto_user'),
                password=os.getenv('DB_PASSWORD', 'crypto_pass')
            )
            if self.connection_pool:
                print("✓ Database connection pool created successfully")
        except (Exception, psycopg2.DatabaseError) as error:
            print(f"✗ Error creating connection pool: {error}")
            raise

    def get_connection(self):
        """
        Get a connection from the pool

        Returns:
            psycopg2 connection object
        """
        try:
            return self.connection_pool.getconn()
        except (Exception, psycopg2.DatabaseError) as error:
            print(f"✗ Error getting connection from pool: {error}")
            raise

    def return_connection(self, conn):
        """
        Return a connection to the pool

        Args:
            conn: psycopg2 connection object
        """
        try:
            self.connection_pool.putconn(conn)
        except (Exception, psycopg2.DatabaseError) as error:
            print(f"✗ Error returning connection to pool: {error}")
            raise

    def close_all(self):
        """Close all connections in the pool"""
        try:
            if self.connection_pool:
                self.connection_pool.closeall()
                print("✓ All database connections closed")
        except (Exception, psycopg2.DatabaseError) as error:
            print(f"✗ Error closing connection pool: {error}")
            raise

    def test_connection(self) -> bool:
        """
        Test database connectivity

        Returns:
            True if connection successful, False otherwise
        """
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT version();')
            db_version = cursor.fetchone()
            cursor.close()
            self.return_connection(conn)
            print(f"✓ Database connection test successful")
            print(f"  PostgreSQL version: {db_version[0]}")
            return True
        except (Exception, psycopg2.DatabaseError) as error:
            print(f"✗ Database connection test failed: {error}")
            return False
