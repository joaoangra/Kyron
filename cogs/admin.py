import discord
from discord.ext import commands
from discord import app_commands
import re


def get_nitro_font(text: str) -> str:
    return text.upper()


def get_kyron_color(hex_color):
    try:
        if isinstance(hex_color, str):
            return discord.Color(int(hex_color.replace('#', ''), 16))
    except:
        pass
    return discord.Color(0x00A2FF)


class Admin(commands.Cog):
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

    # ---------- CLEAR ----------
    @app_commands.command(name="clear")
    async def clear(self, interaction: discord.Interaction, quantidade: int):

        custom = self.db.get_custom(interaction.guild_id)
        color = get_kyron_color(custom[4] if custom else "00A2FF")

        await interaction.response.defer(ephemeral=True)

        deleted = await interaction.channel.purge(limit=quantidade)

        embed = discord.Embed(
            title=self.resolve_emojis(
                f":white_check_mark: {get_nitro_font('mensagens apagadas')}"
            ),
            description=f"Foram apagadas {len(deleted)} mensagens.",
            color=color
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

    # ---------- KICK ----------
    @app_commands.command(name="kick")
    async def kick(self, interaction: discord.Interaction, member: discord.Member, motivo: str = "Sem motivo"):

        custom = self.db.get_custom(interaction.guild_id)
        color = get_kyron_color(custom[4] if custom else "00A2FF")

        await interaction.response.defer(ephemeral=True)
        await member.kick(reason=motivo)

        embed = discord.Embed(
            title=self.resolve_emojis(
                f":white_check_mark: {get_nitro_font('membro expulso')}"
            ),
            description=f"{member} foi expulso. Motivo: {motivo}",
            color=color
        )

        await interaction.followup.send(embed=embed, ephemeral=True)

    # ---------- BAN ----------
    @app_commands.command(name="ban")
    async def ban(self, interaction: discord.Interaction, member: discord.Member, motivo: str = "Sem motivo"):

        custom = self.db.get_custom(interaction.guild_id)
        color = get_kyron_color(custom[4] if custom else "00A2FF")

        await interaction.response.defer(ephemeral=True)
        await member.ban(reason=motivo)

        embed = discord.Embed(
            title=self.resolve_emojis(
                f":white_check_mark: {get_nitro_font('membro banido')}"
            ),
            description=f"{member} foi banido. Motivo: {motivo}",
            color=color
        )

        await interaction.followup.send(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(Admin(bot))