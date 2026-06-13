import discord
from discord.ext import commands
from discord import app_commands
import re
import aiohttp
from urllib.parse import urlparse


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


def is_valid_url(url: str) -> bool:
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except ValueError:
        return False


def get_kyron_color(dominant_color_hex: str) -> discord.Color:
    try:
        if isinstance(dominant_color_hex, int):
            return discord.Color(dominant_color_hex)
        dominant_color_hex = str(dominant_color_hex).lstrip('#')
        return discord.Color(int(dominant_color_hex, 16))
    except (ValueError, TypeError):
        return discord.Color(0x00A2FF)


# --- COG PRINCIPAL ---
class KyronConfig(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = bot.db

    # --- PERMISSÃO: somente “cargos full” (dono + administrator + role admin_role_id) ---
    def has_full_admin_access(self, interaction: discord.Interaction) -> bool:
        guild = interaction.guild
        if guild is None or interaction.user is None:
            return False

        # Owner
        if getattr(guild, 'owner_id', None) and interaction.user.id == guild.owner_id:
            return True

        # Admin do Discord
        perms = getattr(interaction.user, 'guild_permissions', None)
        if perms and getattr(perms, 'administrator', False):
            return True

        # Role admin_role_id
        try:
            cfg = self.db.get_config(guild.id)
            # guild_configs: 0:guild_id, 1:welcome, 2:updates, 3:rules, 4:w_msg, 5:r_msg, 6:admin_role
            admin_role_id = cfg[6] if cfg and len(cfg) > 6 else None
            if not admin_role_id:
                return False

            member = guild.get_member(interaction.user.id)
            if not member:
                return False
            return any(r.id == admin_role_id for r in member.roles)
        except Exception:
            return False

    def resolve_emojis_global(self, text: str) -> str:
        if not text:
            return ""

        def replace(match: re.Match):
            name = match.group(1)
            emoji = discord.utils.get(self.bot.emojis, name=name, animated=True)
            if not emoji:
                emoji = discord.utils.get(self.bot.emojis, name=name)
            return str(emoji) if emoji else f":{name}:"

        return re.sub(r':([a-zA-Z0-9_]+):', replace, text)

    def _get_emoji_url(self, name: str):
        emoji = discord.utils.get(self.bot.emojis, name=name)
        return emoji.url if emoji else None

    def _resolve_emoji_for_component(self, emoji_name_str: str):
        if emoji_name_str.startswith(':') and emoji_name_str.endswith(':'):
            name = emoji_name_str[1:-1]
            emoji_obj = discord.utils.get(self.bot.emojis, name=name, animated=True)
            if not emoji_obj:
                emoji_obj = discord.utils.get(self.bot.emojis, name=name)
            return emoji_obj if emoji_obj else '🔹'
        return emoji_name_str

    @app_commands.command(name="configbot", description="Painel Administrativo Kyron Premium.")
    async def configbot(self, interaction: discord.Interaction):
        if not self.has_full_admin_access(interaction):
            return await interaction.response.send_message(
                self.resolve_emojis_global(":lock: Apenas cargos full podem usar este painel."),
                ephemeral=True
            )

        custom = self.db.get_custom(interaction.guild_id)
        # bot_customization: 0:id, 1:guild_id, 2:bot_name, 3:bot_avatar, 4:embed_color, 5:created_at
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)

        title = self.resolve_emojis_global(f":sparkles: {get_nitro_font('KYRON | PAINEL DE CONTROLE')} :sparkles:")
        embed = discord.Embed(
            title=title,
            description=(
                f"{get_clean_divider()}\n"
                f"Olá, {interaction.user.mention}! Este painel é **exclusivo** para configuração avançada do servidor.\n\n"
                f":gear: **{get_nitro_font('Configurações do Sistema')}**\n"
                f"- Canais, identidade e recursos gerais do Kyron\n"
                f"\n:art: **{get_nitro_font('Personalização Visual')}**\n"
                f"- Cor predominante e estilo dos embeds\n\n"
                f"{self.resolve_emojis_global(':menu_icon: **Selecione uma opção no menu abaixo:**')}\n"
                f"{get_clean_divider()}"
            ),
            color=kyron_color
        )

        logo_url = self._get_emoji_url("kyron_logo")
        if logo_url:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience", icon_url=logo_url)
        else:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience")

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        embed.set_footer(text="Gerenciamento Exclusivo Kyron Premium")

        view = MainConfigView(self.db, self.bot, self.resolve_emojis_global, self._resolve_emoji_for_component, self.has_full_admin_access)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class MainConfigView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=900)
        self.db = db
        self.bot = bot
        self.emoji_resolver = emoji_resolver
        self.component_emoji_resolver = component_emoji_resolver
        self.access_check = access_check

        options = [
            discord.SelectOption(label="Canais do Sistema", description="Boas-vindas, Updates e Regras.", 
                               emoji=component_emoji_resolver(":channel_icon:"), value="Canais"),
            discord.SelectOption(label="Editor de Mensagens", description="Textos automáticos e formato.", 
                               emoji=component_emoji_resolver(":message_icon:"), value="Mensagens"),
            discord.SelectOption(label="Identidade do Bot", description="Nome, avatar/banner e estilo.", 
                               emoji=component_emoji_resolver(":bot_icon:"), value="Identidade"),
            discord.SelectOption(label="Construtor de Embeds", description="Crie embeds profissionais.", 
                               emoji=component_emoji_resolver(":embed_icon:"), value="Embeds"),
            discord.SelectOption(label="Módulo de Vendas", description="Crie embeds de produtos/serviços.", 
                               emoji=component_emoji_resolver(":sales_icon:"), value="Vendas"),
            discord.SelectOption(label="Emojis Globais", description="Lista de emojis disponíveis.", 
                               emoji=component_emoji_resolver(":emoji_icon:"), value="Emojis"),
            discord.SelectOption(label="Guia de Placeholders", description="Variáveis para customização.", 
                               emoji=component_emoji_resolver(":info_icon:"), value="Guia"),
        ]

        self.select_menu = discord.ui.Select(
            placeholder="💠 Clique para navegar nas configurações...",
            options=options,
            custom_id="main_select",
            min_values=1,
            max_values=1
        )
        self.select_menu.callback = self.select_callback
        self.add_item(self.select_menu)

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not self.access_check(interaction):
            await interaction.response.send_message(self.emoji_resolver(":lock: Acesso negado."), ephemeral=True)
            return False
        return True

    async def select_callback(self, interaction: discord.Interaction):
        choice = self.select_menu.values[0]
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)

        if choice == "Canais":
            cfg = self.db.get_config(interaction.guild_id)
            embed = discord.Embed(
                title=self.emoji_resolver(f":channel_icon: {get_nitro_font('Canais do Sistema')}"), 
                color=kyron_color
            )
            # guild_configs: 1:welcome, 2:updates, 3:rules
            embed.add_field(name="Boas-vindas", value=f"<#{cfg[1]}>" if cfg and cfg[1] else "❌ *Não definido*", inline=True)
            embed.add_field(name="Updates", value=f"<#{cfg[2]}>" if cfg and cfg[2] else "❌ *Não definido*", inline=True)
            embed.add_field(name="Regras", value=f"<#{cfg[3]}>" if cfg and len(cfg) > 3 and cfg[3] else "❌ *Não definido*", inline=True)

            await interaction.response.edit_message(embed=embed, view=ChannelConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))

        elif choice == "Mensagens":
            embed = discord.Embed(title=self.emoji_resolver(f":message_icon: {get_nitro_font('Editor de Mensagens')}"), color=kyron_color)
            await interaction.response.edit_message(embed=embed, view=MessageConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))

        elif choice == "Identidade":
            embed = discord.Embed(title=self.emoji_resolver(f":bot_icon: {get_nitro_font('Identidade do Bot')}"), color=kyron_color)
            # bot_customization: 2:bot_name, 3:bot_avatar
            embed.add_field(name="Nome", value=f"`{custom[2]}`" if custom and custom[2] else "`Kyron`", inline=True)
            embed.add_field(name="Avatar/Banner", value="✅ *Definido*" if custom and custom[3] else "❌ *Não definido*", inline=True)
            embed.add_field(name="Cor Predominante", value=f"`#{dominant_color_hex}`", inline=True)
            await interaction.response.edit_message(embed=embed, view=VisualConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))

        elif choice == "Embeds":
            embed = discord.Embed(title=self.emoji_resolver(f":embed_icon: {get_nitro_font('Construtor de Embeds')}"), color=kyron_color)
            await interaction.response.edit_message(embed=embed, view=PremiumEmbedView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))

        elif choice == "Vendas":
            await interaction.response.send_message(self.emoji_resolver(":info_icon: Use o comando `/salespanel` para gerenciar as vendas."), ephemeral=True)

        elif choice == "Emojis":
            emojis = list(self.bot.emojis)[:25]
            desc = "\n".join([f"{str(e)}  →  `:{e.name}:`" for e in emojis]) if emojis else "Nenhum emoji encontrado."
            embed = discord.Embed(
                title=self.emoji_resolver(f":emoji_icon: {get_nitro_font('Emojis Globais')}"), 
                description=desc, 
                color=kyron_color
            )
            await interaction.response.edit_message(embed=embed, view=self)

        elif choice == "Guia":
            embed = discord.Embed(
                title=self.emoji_resolver(f":info_icon: {get_nitro_font('Guia de Placeholders')}"),
                description=(
                    f"{get_clean_divider()}\n"
                    f"`{{user}}` - Menção\n"
                    f"`{{name}}` - Nome\n"
                    f"`{{guild}}` - Servidor\n"
                    f"`{{member_count}}` - Membros\n"
                    f"{get_clean_divider()}"
                ),
                color=kyron_color
            )
            await interaction.response.edit_message(embed=embed, view=self)


# ---- VIEWS DE APOIO ----
class ChannelConfigView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver
        self.access_check = access_check

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not self.access_check(interaction):
            await interaction.response.send_message(self.emoji_resolver(":lock: Acesso negado."), ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Boas-vindas", style=discord.ButtonStyle.primary, emoji='👋', custom_id="set_welcome")
    async def set_welcome_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Selecione o canal de **Boas-vindas**:",
            view=ChannelSelectView(self.db, self.bot, "welcome_channel_id", self.emoji_resolver, self.component_emoji_resolver, self.access_check),
            embed=None
        )

    @discord.ui.button(label="Updates", style=discord.ButtonStyle.primary, emoji='📢', custom_id="set_updates")
    async def set_updates_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Selecione o canal de **Updates/Anúncios**:",
            view=ChannelSelectView(self.db, self.bot, "updates_channel_id", self.emoji_resolver, self.component_emoji_resolver, self.access_check),
            embed=None
        )

    @discord.ui.button(label="Regras", style=discord.ButtonStyle.primary, emoji='📜', custom_id="set_rules")
    async def set_rules_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Selecione o canal de **Regras**:",
            view=ChannelSelectView(self.db, self.bot, "rules_channel_id", self.emoji_resolver, self.component_emoji_resolver, self.access_check),
            embed=None
        )

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.red, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sparkles: {get_nitro_font('KYRON | PAINEL DE CONTROLE')} :sparkles:")
        embed = discord.Embed(
            title=title,
            description=(
                f"{get_clean_divider()}\n"
                f"Olá, {interaction.user.mention}! Este painel é **exclusivo** para configuração avançada do servidor.\n\n"
                f":gear: **{get_nitro_font('Configurações do Sistema')}**\n"
                f"- Canais, identidade e recursos gerais do Kyron\n"
                f"\n:art: **{get_nitro_font('Personalização Visual')}**\n"
                f"- Cor predominante e estilo dos embeds\n\n"
                f"{self.emoji_resolver(':menu_icon: **Selecione uma opção no menu abaixo:**')}\n"
                f"{get_clean_divider()}"
            ),
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=MainConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))


class ChannelSelectView(discord.ui.View):
    def __init__(self, db, bot, config_key, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=300)
        self.db, self.bot, self.config_key = db, bot, config_key
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver
        self.access_check = access_check

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not self.access_check(interaction):
            await interaction.response.send_message(self.emoji_resolver(":lock: Acesso negado."), ephemeral=True)
            return False
        return True

    @discord.ui.select(cls=discord.ui.ChannelSelect, channel_types=[discord.ChannelType.text], placeholder="Escolha o canal...", custom_id="channel_sel")
    async def select_channel_callback(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        channel_id = select.values[0].id
        self.db.update_config(interaction.guild_id, self.config_key, channel_id)
        await interaction.response.send_message(self.emoji_resolver(f":success_icon: Canal configurado para <#{channel_id}>!"), ephemeral=True)


class MessageConfigView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver
        self.access_check = access_check

    @discord.ui.button(label="Boas-vindas", style=discord.ButtonStyle.primary, emoji='👋', custom_id="edit_welcome_message")
    async def edit_welcome_message_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ConfigModal(self.db, self.emoji_resolver, interaction.guild_id, "welcome_message"))

    @discord.ui.button(label="Regras", style=discord.ButtonStyle.primary, emoji='📜', custom_id="edit_rules_message")
    async def edit_rules_message_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RulesMessageEditorModal(self.bot, self.emoji_resolver, self.db.get_custom(interaction.guild_id)))

    @discord.ui.button(label="Editar Mensagem por ID", style=discord.ButtonStyle.secondary, emoji='✏️', custom_id="edit_message_by_id")
    async def edit_message_by_id_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(UniversalMessageEditorModal(self.bot, self.emoji_resolver, self.db.get_custom(interaction.guild_id)))

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.red, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sparkles: {get_nitro_font('KYRON | PAINEL DE CONTROLE')} :sparkles:")
        embed = discord.Embed(
            title=title,
            description=(
                f"{get_clean_divider()}\n"
                f"Olá, {interaction.user.mention}! Este painel é **exclusivo** para configuração avançada do servidor.\n\n"
                f":gear: **{get_nitro_font('Configurações do Sistema')}**\n"
                f"- Canais, identidade e recursos gerais do Kyron\n"
                f"\n:art: **{get_nitro_font('Personalização Visual')}**\n"
                f"- Cor predominante e estilo dos embeds\n\n"
                f"{self.emoji_resolver(':menu_icon: **Selecione uma opção no menu abaixo:**')}\n"
                f"{get_clean_divider()}"
            ),
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=MainConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))


class ConfigModal(discord.ui.Modal, title="Editar Texto"):
    text_input = discord.ui.TextInput(label="Novo Texto", style=discord.TextStyle.paragraph, required=True)

    def __init__(self, db, emoji_resolver, guild_id, config_key):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id, self.config_key = db, emoji_resolver, guild_id, config_key

    async def on_submit(self, interaction: discord.Interaction):
        self.db.update_config(self.guild_id, self.config_key, self.text_input.value)
        await interaction.response.send_message(self.emoji_resolver(":success_icon: Texto atualizado!"), ephemeral=True)


class RulesMessageEditorModal(discord.ui.Modal, title="Editar Mensagem de Regras"):
    new_title = discord.ui.TextInput(label="Novo Título (Opcional)", placeholder="Deixe em branco para manter", required=False)
    new_description = discord.ui.TextInput(label="Nova Descrição (Opcional)", style=discord.TextStyle.paragraph, placeholder="Deixe em branco para manter", required=False)
    message_id_input = discord.ui.TextInput(label="ID da Mensagem das Regras", placeholder="ID da mensagem para editar", required=True)

    def __init__(self, bot, emoji_resolver, custom_config):
        super().__init__()
        self.bot, self.emoji_resolver, self.custom_config = bot, emoji_resolver, custom_config

    async def on_submit(self, interaction: discord.Interaction):
        try:
            message_id = int(self.message_id_input.value)
            channel = interaction.channel
            message = await channel.fetch_message(message_id)
            if not message.embeds:
                return await interaction.response.send_message(self.emoji_resolver(":error_icon: Mensagem sem embed."), ephemeral=True)

            orig = message.embeds[0]
            dominant_color_hex = self.custom_config[4] if self.custom_config and len(self.custom_config) > 4 and self.custom_config[4] else "00A2FF"
            kyron_color = get_kyron_color(dominant_color_hex)

            embed = discord.Embed(
                title=self.emoji_resolver(self.new_title.value) if self.new_title.value else orig.title,
                description=self.emoji_resolver(self.new_description.value) if self.new_description.value else orig.description,
                color=kyron_color
            )
            if orig.image: embed.set_image(url=orig.image.url)
            await message.edit(embed=embed)
            await interaction.response.send_message(self.emoji_resolver(":success_icon: Regras atualizadas!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro: {e}"), ephemeral=True)


class UniversalMessageEditorModal(discord.ui.Modal, title="Editor Universal"):
    new_title = discord.ui.TextInput(label="Título", required=False)
    new_description = discord.ui.TextInput(label="Descrição", style=discord.TextStyle.paragraph, required=False)
    new_banner_url = discord.ui.TextInput(label="URL do Banner", required=False)
    message_id_input = discord.ui.TextInput(label="ID da Mensagem", required=True)

    def __init__(self, bot, emoji_resolver, custom_config):
        super().__init__()
        self.bot, self.emoji_resolver, self.custom_config = bot, emoji_resolver, custom_config

    async def on_submit(self, interaction: discord.Interaction):
        try:
            msg_id = int(self.message_id_input.value)
            msg = await interaction.channel.fetch_message(msg_id)
            orig = msg.embeds[0]
            dominant_color_hex = self.custom_config[4] if self.custom_config and len(self.custom_config) > 4 and self.custom_config[4] else "00A2FF"
            kyron_color = get_kyron_color(dominant_color_hex)

            embed = discord.Embed(
                title=self.emoji_resolver(self.new_title.value) if self.new_title.value else orig.title,
                description=self.emoji_resolver(self.new_description.value) if self.new_description.value else orig.description,
                color=kyron_color
            )
            banner = self.new_banner_url.value or (orig.image.url if orig.image else None)
            if banner: embed.set_image(url=banner)
            await msg.edit(embed=embed)
            await interaction.response.send_message(self.emoji_resolver(":success_icon: Mensagem editada!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro: {e}"), ephemeral=True)


class VisualConfigView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver
        self.access_check = access_check

    @discord.ui.button(label="Nome do Bot", style=discord.ButtonStyle.primary, emoji='📝', custom_id="set_bot_name")
    async def set_bot_name_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BotNameModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Avatar do Bot", style=discord.ButtonStyle.primary, emoji='🖼️', custom_id="set_bot_avatar")
    async def set_bot_avatar_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(BotAvatarModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Cor Predominante", style=discord.ButtonStyle.primary, emoji='🎨', custom_id="set_dominant_color")
    async def set_dominant_color_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(DominantColorModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.red, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sparkles: {get_nitro_font('KYRON | PAINEL DE CONTROLE')} :sparkles:")
        embed = discord.Embed(
            title=title,
            description=(
                f"{get_clean_divider()}\n"
                f"Olá, {interaction.user.mention}! Este painel é **exclusivo** para configuração avançada do servidor.\n\n"
                f":gear: **{get_nitro_font('Configurações do Sistema')}**\n"
                f"- Canais, identidade e recursos gerais do Kyron\n"
                f"\n:art: **{get_nitro_font('Personalização Visual')}**\n"
                f"- Cor predominante e estilo dos embeds\n\n"
                f"{self.emoji_resolver(':menu_icon: **Selecione uma opção no menu abaixo:**')}\n"
                f"{get_clean_divider()}"
            ),
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=MainConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))


class BotNameModal(discord.ui.Modal, title="Configurar Nome do Bot"):
    bot_name_input = discord.ui.TextInput(label="Novo Nome do Bot", placeholder="Ex: Kyron", required=True, max_length=32)

    def __init__(self, db, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id = db, emoji_resolver, guild_id
        custom = self.db.get_custom(guild_id)
        if custom and custom[2]: self.bot_name_input.default_value = custom[2]

    async def on_submit(self, interaction: discord.Interaction):
        self.db.update_custom(self.guild_id, "bot_name", self.bot_name_input.value)
        await interaction.response.send_message(self.emoji_resolver(f":success_icon: Nome atualizado para `{self.bot_name_input.value}`!"), ephemeral=True)


class BotAvatarModal(discord.ui.Modal, title="Configurar Avatar/Banner"):
    avatar_url_input = discord.ui.TextInput(label="URL da Imagem", placeholder="Link direto (jpg, png, webp)", required=True)

    def __init__(self, db, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id = db, emoji_resolver, guild_id
        custom = self.db.get_custom(guild_id)
        if custom and custom[3]: self.avatar_url_input.default_value = custom[3]

    async def on_submit(self, interaction: discord.Interaction):
        if not is_valid_url(self.avatar_url_input.value):
            return await interaction.response.send_message(self.emoji_resolver(":error_icon: URL inválida."), ephemeral=True)
        self.db.update_custom(self.guild_id, "bot_avatar", self.avatar_url_input.value)
        await interaction.response.send_message(self.emoji_resolver(":success_icon: Imagem atualizada!"), ephemeral=True)


class DominantColorModal(discord.ui.Modal, title="Configurar Cor"):
    color_hex_input = discord.ui.TextInput(label="Cor HEX (sem #)", placeholder="Ex: 00A2FF", required=True, max_length=6)

    def __init__(self, db, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id = db, emoji_resolver, guild_id
        custom = self.db.get_custom(guild_id)
        if custom and custom[4]: self.color_hex_input.default_value = custom[4]

    async def on_submit(self, interaction: discord.Interaction):
        val = self.color_hex_input.value.upper()
        if not re.fullmatch(r'[0-9A-F]{6}', val):
            return await interaction.response.send_message(self.emoji_resolver(":error_icon: HEX inválido."), ephemeral=True)
        self.db.update_custom(self.guild_id, "embed_color", val)
        await interaction.response.send_message(self.emoji_resolver(f":success_icon: Cor atualizada para `#{val}`!"), ephemeral=True)


class PremiumEmbedView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver, access_check):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver
        self.access_check = access_check

    @discord.ui.button(label="Criar Embed", style=discord.ButtonStyle.green, emoji='➕', custom_id="create_embed")
    async def create_embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Selecione o canal:", view=EmbedChannelSelectView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver), ephemeral=True)

    @discord.ui.button(label="Editar Embed", style=discord.ButtonStyle.secondary, emoji='✏️', custom_id="edit_embed")
    async def edit_embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(UniversalMessageEditorModal(self.bot, self.emoji_resolver, self.db.get_custom(interaction.guild_id)))

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.red, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sparkles: {get_nitro_font('KYRON | PAINEL DE CONTROLE')} :sparkles:")
        embed = discord.Embed(
            title=title,
            description=(
                f"{get_clean_divider()}\n"
                f"Olá, {interaction.user.mention}! Este painel é **exclusivo** para configuração avançada do servidor.\n\n"
                f":gear: **{get_nitro_font('Configurações do Sistema')}**\n"
                f"- Canais, identidade e recursos gerais do Kyron\n"
                f"\n:art: **{get_nitro_font('Personalização Visual')}**\n"
                f"- Cor predominante e estilo dos embeds\n\n"
                f"{self.emoji_resolver(':menu_icon: **Selecione uma opção no menu abaixo:**')}\n"
                f"{get_clean_divider()}"
            ),
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=MainConfigView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver, self.access_check))


class EmbedChannelSelectView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=300)
        self.db, self.bot, self.emoji_resolver = db, bot, emoji_resolver

    @discord.ui.select(cls=discord.ui.ChannelSelect, channel_types=[discord.ChannelType.text], placeholder="Escolha o canal...", custom_id="embed_channel_sel")
    async def select_channel_callback(self, interaction: discord.Interaction, select: discord.ui.ChannelSelect):
        channel_id = select.values[0].id
        channel = self.bot.get_channel(channel_id)
        await interaction.response.send_modal(EmbedBuilderModal(channel, self.emoji_resolver, self.bot, self.db.get_custom(interaction.guild_id)))


class EmbedBuilderModal(discord.ui.Modal, title="Construtor de Embed"):
    embed_title = discord.ui.TextInput(label="Título", required=True)
    embed_description = discord.ui.TextInput(label="Descrição", style=discord.TextStyle.paragraph, required=True)
    embed_banner = discord.ui.TextInput(label="Banner URL", required=False)

    def __init__(self, channel, emoji_resolver, bot, custom_config):
        super().__init__()
        self.channel, self.emoji_resolver, self.bot, self.custom_config = channel, emoji_resolver, bot, custom_config

    async def on_submit(self, interaction: discord.Interaction):
        dominant_color_hex = self.custom_config[4] if self.custom_config and len(self.custom_config) > 4 and self.custom_config[4] else "00A2FF"
        embed = discord.Embed(title=self.emoji_resolver(self.embed_title.value), description=self.emoji_resolver(self.embed_description.value), color=get_kyron_color(dominant_color_hex))
        if self.embed_banner.value: embed.set_image(url=self.embed_banner.value)
        await self.channel.send(embed=embed)
        await interaction.response.send_message(self.emoji_resolver(":success_icon: Embed enviado!"), ephemeral=True)


async def setup(bot):
    if not hasattr(bot, 'http_session'):
        bot.http_session = aiohttp.ClientSession()
    await bot.add_cog(KyronConfig(bot))
