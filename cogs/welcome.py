import discord
from discord.ext import commands
import re

# ---------- FORMATAÇÃO ----------
def get_nitro_font(text: str) -> str:
    char_map = {
        'A':'𝗔','B':'𝗕','C':'𝗖','D':'𝗗','E':'𝗘','F':'𝗙','G':'𝗚','H':'𝗛','I':'𝗜','J':'𝗝','K':'𝗞','L':'𝗟','M':'𝗠',
        'N':'𝗡','O':'𝗢','P':'𝗣','Q':'𝗤','R':'𝗥','S':'𝗦','T':'𝗧','U':'𝗨','V':'𝗩','W':'𝗪','X':'𝗫','Y':'𝗬','Z':'𝗭',
        'a':'𝗮','b':'𝗯','c':'𝗰','d':'𝗱','e':'𝗲','f':'𝗳','g':'𝗴','h':'𝗵','i':'𝗶','j':'𝗷','k':'𝗸','l':'𝗹','m':'𝗺',
        'n':'𝗻','o':'𝗼','p':'𝗽','q':'𝗾','r':'𝗿','s':'𝘀','t':'𝘁','u':'𝘂','v':'𝘃','w':'𝘄','x':'𝘅','y':'𝘆','z':'𝘇',
        '0':'𝟬','1':'𝟭','2':'𝟮','3':'𝟯','4':'𝟰','5':'𝟱','6':'𝟲','7':'𝟳','8':'𝟴','9':'𝟵',
        ' ':' '
    }
    return ''.join(char_map.get(c, c) for c in text)

def get_clean_divider(length=35):
    return "─" * length

def get_kyron_color(hex_color):
    try:
        if isinstance(hex_color, int):
            return discord.Color(hex_color)

        if isinstance(hex_color, str):
            return discord.Color(int(hex_color.replace('#', ''), 16))

    except:
        pass

    return discord.Color(0x00A2FF)


class Welcome(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    def resolve_emojis(self, text):
        if not text:
            return ""

        def repl(m):
            name = m.group(1)
            emoji = discord.utils.get(self.bot.emojis, name=name)
            return str(emoji) if emoji else f":{name}:"

        return re.sub(r':([a-zA-Z0-9_]+):', repl, text)

    def resolve_placeholders(self, text, member, guild):
        return (
            text.replace("{user}", member.mention)
                .replace("{name}", member.name)
                .replace("{guild}", guild.name)
                .replace("{member_count}", str(guild.member_count))
                .replace("{id}", str(member.id))
        )

    @commands.Cog.listener()
    async def on_member_join(self, member):
        guild = member.guild

        config = self.db.get_config(guild.id)
        custom = self.db.get_custom(guild.id)

        # CONFIG
        welcome_channel_id = config[1] if config else None
        welcome_message = config[6] if config and len(config) > 6 else "Bem-vindo {user}!"

        if not welcome_channel_id:
            return

        channel = self.bot.get_channel(welcome_channel_id)
        if not channel:
            return

        # CUSTOM (BANCO REAL)
        bot_name = custom[2] if custom and len(custom) > 2 else "Kyron"
        bot_avatar = custom[3] if custom and len(custom) > 3 else None
        embed_color = custom[4] if custom and len(custom) > 4 else "00A2FF"

        color = get_kyron_color(embed_color)

        # PROCESSAMENTO
        msg = self.resolve_placeholders(welcome_message, member, guild)
        msg = self.resolve_emojis(msg)

        title = self.resolve_emojis(
            f":wave: {get_nitro_font(f'NOVO MEMBRO EM {guild.name.upper()}')}"
        )

        embed = discord.Embed(
            title=title,
            description=f"{get_clean_divider()}\n{msg}\n{get_clean_divider()}",
            color=color
        )

        embed.set_author(
            name=bot_name,
            icon_url=bot_avatar if bot_avatar else None
        )

        embed.set_thumbnail(url=member.display_avatar.url)
        embed.set_footer(text=f"ID: {member.id}")
        embed.timestamp = discord.utils.utcnow()

        try:
            await channel.send(embed=embed)
        except Exception as e:
            print(f"[Welcome Error] {e}")


async def setup(bot):
    await bot.add_cog(Welcome(bot))