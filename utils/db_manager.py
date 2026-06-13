import mysql.connector
import os
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

class Database:
    def __init__(self):
        self.config = {
            'host': os.getenv('DB_HOST', 'localhost'),
            'user': os.getenv('DB_USER', 'root'),
            'password': os.getenv('DB_PASSWORD', ''),
            'database': os.getenv('DB_NAME', 'Kyron')
        }

    def get_connection(self):
        return mysql.connector.connect(**self.config)

    def execute(self, query, params=()):
        conn = self.get_connection()
        cursor = conn.cursor(buffered=True)
        try:
            cursor.execute(query, params)
            conn.commit()
            result = []
            if cursor.description:
                result = cursor.fetchall()
            return result
        finally:
            cursor.close()
            conn.close()

    # ---------------- CONFIG (Tabela: guild_configs) ----------------
    # Estrutura: guild_id, welcome_channel_id, updates_channel_id, rules_channel_id, welcome_message, rules_message, admin_role_id
    def get_config(self, guild_id):
        res = self.execute(
            "SELECT * FROM guild_configs WHERE guild_id = %s",
            (guild_id,)
        )

        if not res:
            self.execute(
                "INSERT INTO guild_configs (guild_id) VALUES (%s)",
                (guild_id,)
            )
            return self.get_config(guild_id)

        return res[0]

    def update_config(self, guild_id, column, value):
        # Validação básica para evitar SQL Injection no nome da coluna
        allowed_columns = ["welcome_channel_id", "updates_channel_id", "rules_channel_id", "welcome_message", "rules_message", "admin_role_id"]
        if column not in allowed_columns:
            raise ValueError(f"Coluna {column} não permitida.")
            
        query = f"UPDATE guild_configs SET {column} = %s WHERE guild_id = %s"
        self.execute(query, (value, guild_id))

    # ---------------- CUSTOM (Tabela: bot_customization) ----------------
    # Estrutura: id, guild_id, bot_name, bot_avatar, embed_color, created_at
    def get_custom(self, guild_id):
        res = self.execute(
            "SELECT * FROM bot_customization WHERE guild_id = %s",
            (guild_id,)
        )

        if not res:
            self.execute(
                "INSERT INTO bot_customization (guild_id) VALUES (%s)",
                (guild_id,)
            )
            return self.get_custom(guild_id)

        return res[0]

    def update_custom(self, guild_id, column, value):
        # Validação básica para evitar SQL Injection no nome da coluna
        allowed_columns = ["bot_name", "bot_avatar", "embed_color"]
        if column not in allowed_columns:
            raise ValueError(f"Coluna {column} não permitida.")

        query = f"UPDATE bot_customization SET {column} = %s WHERE guild_id = %s"
        self.execute(query, (value, guild_id))
