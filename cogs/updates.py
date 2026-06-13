import discord
from discord.ext import commands
from discord import app_commands
import re

# --- FUNÇÕES DE FORMATAÇÃO ELITE ---
def get_nitro_font(text: str) -> str:
    char_map = {
        'A': '𝗔', 'B': '𝗕', 'C': '𝗖', 'D': '𝗗', 'E': '𝗘', 'F': '𝗙', 'G': '𝗚', 'H': '𝗛', 'I': '𝗜', 'J': '𝗝', 'K': '𝗞', 'L': '𝗟', 'M': '𝗠',
        'N': '𝗡', 'O': '𝗢', 'P': '𝗣', 'Q': '𝗤', 'R': '𝗥', 'S': '𝗦', 'T': '𝗧', 'U': '𝗨', 'V': '𝗩', 'W': '𝗪', 'X': '𝗫', 'Y': '𝗬', 'Z': '𝗭',
        'a': '𝗮', 'b': '𝗯', 'c': '𝗰', 'd': '𝗱', 'e': '𝗲', 'f': '𝗳', 'g': '𝗴', 'h': '𝗵', 'i': '𝗶', 'j': '𝗷', 'k': '𝗸', 'l': '𝗹', 'm': '𝗺',
        'n': '𝗻', 'o': '𝗼', 'p': '𝗽', 'q': '𝗾', 'r': '𝗿', 's': '𝘀', 't': '𝘁', 'u': '𝘂', 'v': '𝘃', 'w': '𝘄', 'x': '𝘅', 'y': '𝘆', 'z': '𝘇',
        '0': '𝟬', '1': '𝟭', '2': '𝟮', '3': '𝟯', '4': '𝟰', '5': '𝟱', '6': '𝟲', '7': '𝟳', '8': '𝟴', '9': '𝟵',
        ' ': ' '
    }
    return ''.join(char_map.get(char, char) for char in text)

def get_clean_divider(length: int = 35, char: str = '─') -> str:
    return char * length

def get_kyron_color(dominant_color_hex: str) -> discord.Color:
    try:
        if isinstance(dominant_color_hex, int):
            return discord.Color(dominant_color_hex)
        elif isinstance(dominant_color_hex, str):
            dominant_color_hex = dominant_color_hex.lstrip('#')
            return discord.Color(int(dominant_color_hex, 16))
        else:
            return discord.Color(0x00A2FF)
    except (ValueError, TypeError):
        return discord.Color(0x00A2FF)

class Updates(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    def resolve_emojis_global(self, text: str):
        if not text: return ""
        def replace(match):
            name = match.group(1)
            emoji = discord.utils.get(self.bot.emojis, name=name, animated=True)
            if not emoji: emoji = discord.utils.get(self.bot.emojis, name=name)
            return str(emoji) if emoji else f":{name}:"
        return re.sub(r':([a-zA-Z0-9_]+):', replace, text)

    def _get_emoji_url(self, name: str):
        emoji = discord.utils.get(self.bot.emojis, name=name)
        return emoji.url if emoji else None

    @app_commands.command(name="postupdate", description="Envia um update/changelog oficial com estilo premium.")
    @app_commands.describe(
        titulo="Título da atualização",
        versao="Ex: v1.0.2",
        conteudo="Novidades (use | para quebra de linha)",
        everyone="Marcar @everyone?"
    )
    @app_commands.default_permissions(administrator=True)
    async def postupdate(self, interaction: discord.Interaction, titulo: str, versao: str, conteudo: str, everyone: bool = False):
        config = self.db.get_config(interaction.guild_id)
        custom = self.db.get_custom(interaction.guild_id)

        channel_id = config[5] if config and len(config) > 5 else None # updates_channel_id
        bot_banner_url = custom[3] if custom and len(custom) > 3 else None
        update_footer = custom[5] if custom and len(custom) > 5 else "Elite Experience"
        bot_name = custom[1] if custom and len(custom) > 1 else "Kyron"
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        
        if not channel_id:
            return await interaction.response.send_message(self.resolve_emojis_global(":error_icon: Configure o canal de updates no `/configbot` primeiro."), ephemeral=True)
        
        channel = self.bot.get_channel(channel_id)
        if not channel:
            return await interaction.response.send_message(self.resolve_emojis_global(":error_icon: Canal de updates não encontrado."), ephemeral=True)

        content_fmt = conteudo.replace("|", "\n")
        
        embed_title = self.resolve_emojis_global(f":update_icon: {get_nitro_font(f'{titulo.upper()} - {versao.upper()}')} :update_icon:")
        embed_description = (
            f"{get_clean_divider()}\n"
            f"{self.resolve_emojis_global(content_fmt)}\n\n"
            f"{get_clean_divider()}"
        )

        embed = discord.Embed(
            title=embed_title,
            description=embed_description,
            color=kyron_color,
            timestamp=interaction.created_at
        )
        
        logo_url = self._get_emoji_url("kyron_logo")
        if logo_url:
            embed.set_author(name=f"{bot_name} • {update_footer}", icon_url=logo_url)
        else:
            embed.set_author(name=f"{bot_name} • {update_footer}")
        
        if bot_banner_url: 
            embed.set_image(url=bot_banner_url)

        msg_content = "@everyone" if everyone else None
        await channel.send(content=msg_content, embed=embed)
        
        # Salva no banco de dados
        self.db.execute(
            "INSERT INTO bot_updates (guild_id, title, content, version) VALUES (?, ?, ?, ?)",
            (interaction.guild_id, titulo, content_fmt, versao)
        )
        
        await interaction.response.send_message(self.resolve_emojis_global(":success_icon: Update enviado com sucesso!"), ephemeral=True)

async def setup(bot):
    await bot.add_cog(Updates(bot))
