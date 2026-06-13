import traceback

import discord
from discord.ext import commands
import os
from dotenv import load_dotenv
from utils.db_manager import Database

# Carrega as variáveis do arquivo .env
load_dotenv()


class ProfessionalBot(commands.Bot):
    def __init__(self):
        # Ativamos todas as Intents para evitar problemas de permissão no início
        intents = discord.Intents.all()
        super().__init__(
            command_prefix=self.get_prefix_db,
            intents=intents,
            help_command=None
        )
        self.db = Database()

    async def get_prefix_db(self, bot, message):
        if not message.guild:
            return "!"
        config = self.db.get_config(message.guild.id)
        # O prefixo está na coluna 10 do banco de dados
        return config[10] if config and len(config) > 10 else "!"

    async def setup_hook(self):
        # Carregamento automático de todos os módulos na pasta cogs
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                try:
                    await self.load_extension(f'cogs.{filename[:-3]}')
                    print(f'✅ Módulo {filename} carregado.')
                except Exception as e:
                    print(f'❌ Falha ao carregar {filename}: {e}')

                    import traceback


        
        # Sincroniza os comandos de barra (/) com o Discord
        await self.tree.sync()

    async def on_ready(self):
        print(f'🚀 Bot Online!')
        print(f'Nome: {self.user}')
        print(f'ID: {self.user.id}')
        print(f'Conectado em {len(self.guilds)} servidores.')
        print('---------------------------------------')

if __name__ == "__main__":
    bot = ProfessionalBot()
    
    # Pega o token do .env
    TOKEN = os.getenv('DISCORD_TOKEN')
    
    if TOKEN:
        print("⏳ Iniciando bot... Aguarde a mensagem de confirmação.")
        bot.run(TOKEN)
    else:
        print("❌ ERRO: O token 'DISCORD_TOKEN' não foi encontrado no arquivo .env!")
        print("Verifique se o arquivo se chama exatamente '.env' e se o token está lá dentro.")
