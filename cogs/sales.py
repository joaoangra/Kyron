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
        'a': '𝗮', 'b': '𝗯', 'c': '𝗰', 'd': '𝗱', 'e': '𝗲', 'f': '𝗳', 'g': '𝗴', 'h': '𝗵', 'i': '𝗶', 'j': '𝗝', 'k': '𝗸', 'l': '𝗹', 'm': '𝗺',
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

# --- COG DE VENDAS ---
class SalesModule(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = bot.db
        # MariaDB Syntax: AUTO_INCREMENT instead of AUTOINCREMENT, types like INT, BIGINT, DOUBLE, VARCHAR
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                product_id INT PRIMARY KEY AUTO_INCREMENT,
                guild_id BIGINT NOT NULL,
                name VARCHAR(255) NOT NULL,
                description TEXT,
                price DOUBLE NOT NULL,
                stock INT NOT NULL DEFAULT 0,
                image_url TEXT,
                payment_link TEXT,
                UNIQUE(guild_id, name)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id INT PRIMARY KEY AUTO_INCREMENT,
                guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                product_id INT NOT NULL,
                quantity INT NOT NULL,
                total_price DOUBLE NOT NULL,
                status VARCHAR(50) NOT NULL DEFAULT 'pending',
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id)
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS payment_settings (
                guild_id BIGINT PRIMARY KEY,
                pix_key TEXT,
                payment_gateway VARCHAR(255),
                payment_gateway_api_key TEXT
            )
        """)
        # Adicionada tabela tickets_settings que estava faltando
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tickets_settings (
                guild_id BIGINT PRIMARY KEY,
                ticket_category_id BIGINT
            )
        """)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id INT PRIMARY KEY AUTO_INCREMENT,
                guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL,
                status VARCHAR(50) NOT NULL DEFAULT 'open',
                topic TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                ticket_category_id BIGINT
            )
        """)

    def get_payment_settings(self, guild_id: int):
        # MariaDB: Use %s placeholder
        return self.db.fetch_one("SELECT pix_key, payment_gateway, payment_gateway_api_key FROM payment_settings WHERE guild_id = %s", (guild_id,))

    def update_payment_setting(self, guild_id: int, setting_name: str, setting_value: str):
        # MariaDB: Use INSERT ... ON DUPLICATE KEY UPDATE and %s
        query = f"INSERT INTO payment_settings (guild_id, {setting_name}) VALUES (%s, %s) ON DUPLICATE KEY UPDATE {setting_name} = VALUES({setting_name})"
        self.db.execute(query, (guild_id, setting_value))

    def get_ticket_settings(self, guild_id: int):
        # MariaDB: Use %s placeholder
        return self.db.fetch_one("SELECT ticket_category_id FROM tickets_settings WHERE guild_id = %s", (guild_id,))

    def update_ticket_setting(self, guild_id: int, setting_name: str, setting_value: str):
        # MariaDB: Use INSERT ... ON DUPLICATE KEY UPDATE and %s
        query = f"INSERT INTO tickets_settings (guild_id, {setting_name}) VALUES (%s, %s) ON DUPLICATE KEY UPDATE {setting_name} = VALUES({setting_name})"
        self.db.execute(query, (guild_id, setting_value))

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

    def _resolve_emoji_for_component(self, emoji_name_str: str):
        if emoji_name_str.startswith(':') and emoji_name_str.endswith(':'):
            name = emoji_name_str[1:-1]
            emoji_obj = discord.utils.get(self.bot.emojis, name=name, animated=True)
            if not emoji_obj:
                emoji_obj = discord.utils.get(self.bot.emojis, name=name)
            return emoji_obj if emoji_obj else '🔹'
        return emoji_name_str

    @app_commands.command(name="salespanel", description="Painel de Vendas Kyron.")
    @app_commands.default_permissions(administrator=True)
    async def salespanel(self, interaction: discord.Interaction):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)

        title = self.resolve_emojis_global(f":sales_icon: {get_nitro_font('KYRON | MÓDULO DE VENDAS')} :sales_icon:")
        embed = discord.Embed(
            title=title,
            description=f"{get_clean_divider()}\nGerencie seus produtos e embeds de vendas aqui.\n{get_clean_divider()}",
            color=kyron_color
        )

        kyron_config_cog = self.bot.get_cog("KyronConfig")
        logo_url = kyron_config_cog._get_emoji_url("kyron_logo") if kyron_config_cog else None
        if logo_url:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience", icon_url=logo_url)
        else:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience")

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        
        footer_text = "Gerenciamento Exclusivo Kyron Premium"
        if custom and len(custom) > 0:
            footer_text = custom[-1]
        embed.set_footer(text=footer_text)

        view = SalesMainView(self.db, self.bot, self.resolve_emojis_global, self._resolve_emoji_for_component)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @app_commands.command(name="ticket", description="Gerencie o sistema de tickets.")
    @app_commands.default_permissions(administrator=True)
    async def ticket(self, interaction: discord.Interaction):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)

        title = self.resolve_emojis_global(f":ticket_icon: {get_nitro_font('KYRON | SISTEMA DE TICKETS')}")
        embed = discord.Embed(
            title=title,
            description=f"{get_clean_divider()}\nGerencie as configurações do sistema de tickets aqui.\n{get_clean_divider()}",
            color=kyron_color
        )

        kyron_config_cog = self.bot.get_cog("KyronConfig")
        logo_url = kyron_config_cog._get_emoji_url("kyron_logo") if kyron_config_cog else None
        if logo_url:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience", icon_url=logo_url)
        else:
            embed.set_author(name="Kyron Blue SaaS • Elite Experience")

        if self.bot.user and self.bot.user.avatar:
            embed.set_thumbnail(url=self.bot.user.avatar.url)
        
        footer_text = "Gerenciamento Exclusivo Kyron Premium"
        if custom and len(custom) > 0:
            footer_text = custom[-1]
        embed.set_footer(text=footer_text)

        view = TicketMainView(self.db, self.bot, self.resolve_emojis_global, self._resolve_emoji_for_component)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)


class SalesMainView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver

    @discord.ui.button(label="Criar Embed de Vendas", style=discord.ButtonStyle.green, emoji='➕', custom_id="create_sales_embed")
    async def create_sales_embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Selecione o canal para postar o embed de vendas:", view=SalesChannelSelectView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver), ephemeral=True)

    @discord.ui.button(label="Editar Embed de Vendas", style=discord.ButtonStyle.secondary, emoji='✏️', custom_id="edit_sales_embed")
    async def edit_sales_embed_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        await interaction.response.send_modal(SalesMessageEditorModal(self.bot, self.emoji_resolver, custom))

    @discord.ui.button(label="Gerenciar Produtos", style=discord.ButtonStyle.blurple, emoji='📦', custom_id="manage_products")
    async def manage_products_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self.get_products_embed(interaction.guild_id), view=ProductManagementView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))

    @discord.ui.button(label="Configurações de Pagamento", style=discord.ButtonStyle.blurple, emoji='💳', custom_id="payment_settings")
    async def payment_settings_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self.get_payment_settings_embed(interaction.guild_id), view=PaymentSettingsView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))

    def get_payment_settings_embed(self, guild_id: int) -> discord.Embed:
        custom = self.db.get_custom(guild_id)
        payment_settings = self.bot.get_cog("SalesModule").get_payment_settings(guild_id)
        pix_key = payment_settings[0] if payment_settings and len(payment_settings) > 0 and payment_settings[0] else "Não configurada"
        payment_gateway = payment_settings[1] if payment_settings and len(payment_settings) > 1 and payment_settings[1] else "Nenhum"
        dominant_color_hex = custom[4] if custom and len(custom) > 4 else "00A2FF"
        embed = discord.Embed(title=self.emoji_resolver(f":payment_icon: {get_nitro_font('Configurações de Pagamento')}"), color=get_kyron_color(dominant_color_hex))
        embed.add_field(name="Chave Pix", value=f"`{pix_key}`", inline=False)
        embed.add_field(name="Gateway de Pagamento", value=f"`{payment_gateway}`", inline=False)
        return embed

    def get_products_embed(self, guild_id: int) -> discord.Embed:
        products = self.db.fetch("SELECT product_id, name, price, stock FROM products WHERE guild_id = %s", (guild_id,))
        custom = self.db.get_custom(guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 else "00A2FF"
        embed = discord.Embed(title=self.emoji_resolver(f":product_icon: {get_nitro_font('Gerenciar Produtos')}"), color=get_kyron_color(dominant_color_hex))
        if products:
            for p_id, name, price, stock in products:
                embed.add_field(name=f"ID: {p_id} | {name}", value=f"Preço: R${price:.2f} | Estoque: {stock}", inline=False)
        else:
            embed.description = "Nenhum produto cadastrado ainda."
        return embed

class PaymentSettingsView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver

    @discord.ui.button(label="Configurar Chave Pix", style=discord.ButtonStyle.primary, emoji='🔑', custom_id="set_pix_key")
    async def set_pix_key_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(PixKeyModal(self.db, self.bot, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Configurar Gateway de Pagamento", style=discord.ButtonStyle.primary, emoji='💳', custom_id="set_payment_gateway")
    async def set_payment_gateway_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(PaymentGatewayModal(self.db, self.bot, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.gray, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sales_icon: {get_nitro_font('KYRON | MÓDULO DE VENDAS')} :sales_icon:")
        embed = discord.Embed(
            title=title,
            description=f"{get_clean_divider()}\nGerencie seus produtos e embeds de vendas aqui.\n{get_clean_divider()}",
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=SalesMainView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))

class ProductManagementView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=900)
        self.db, self.bot = db, bot
        self.emoji_resolver, self.component_emoji_resolver = emoji_resolver, component_emoji_resolver

    @discord.ui.button(label="Adicionar Produto", style=discord.ButtonStyle.green, emoji='➕', custom_id="add_product")
    async def add_product_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(ProductModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Editar Produto", style=discord.ButtonStyle.secondary, emoji='✏️', custom_id="edit_product")
    async def edit_product_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(EditProductModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Remover Produto", style=discord.ButtonStyle.red, emoji='🗑️', custom_id="remove_product")
    async def remove_product_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RemoveProductModal(self.db, self.emoji_resolver, interaction.guild_id))

    @discord.ui.button(label="Voltar", style=discord.ButtonStyle.gray, emoji='⬅️', custom_id="back")
    async def back_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        kyron_color = get_kyron_color(dominant_color_hex)
        title = self.emoji_resolver(f":sales_icon: {get_nitro_font('KYRON | MÓDULO DE VENDAS')} :sales_icon:")
        embed = discord.Embed(
            title=title,
            description=f"{get_clean_divider()}\nGerencie seus produtos e embeds de vendas aqui.\n{get_clean_divider()}",
            color=kyron_color
        )
        await interaction.response.edit_message(embed=embed, view=SalesMainView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))

class PixKeyModal(discord.ui.Modal, title="Configurar Chave Pix"):
    pix_key_input = discord.ui.TextInput(label="Chave Pix", placeholder="Digite sua chave Pix", required=True)
    def __init__(self, db, bot, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.bot, self.emoji_resolver, self.guild_id = db, bot, emoji_resolver, guild_id
        payment_settings = self.bot.get_cog("SalesModule").get_payment_settings(self.guild_id)
        if payment_settings and len(payment_settings) > 0 and payment_settings[0]:
            self.pix_key_input.default_value = payment_settings[0]
    async def on_submit(self, interaction: discord.Interaction):
        try:
            pix_key = self.pix_key_input.value
            sales_module = self.bot.get_cog("SalesModule")
            if sales_module:
                sales_module.update_payment_setting(self.guild_id, "pix_key", pix_key)
                await interaction.response.send_message(self.emoji_resolver(":success_icon: Chave Pix configurada com sucesso!"), ephemeral=True)
            else:
                await interaction.response.send_message(self.emoji_resolver(":error_icon: Módulo de Vendas não encontrado."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class PaymentGatewayModal(discord.ui.Modal, title="Configurar Gateway de Pagamento"):
    gateway_name_input = discord.ui.TextInput(label="Nome do Gateway", placeholder="Ex: Mercado Pago, PagSeguro", required=True)
    api_key_input = discord.ui.TextInput(label="Chave API do Gateway", placeholder="Cole sua chave API aqui", style=discord.TextStyle.paragraph, required=False)
    def __init__(self, db, bot, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.bot, self.emoji_resolver, self.guild_id = db, bot, emoji_resolver, guild_id
        payment_settings = self.bot.get_cog("SalesModule").get_payment_settings(self.guild_id)
        if payment_settings:
            if len(payment_settings) > 1 and payment_settings[1]:
                self.gateway_name_input.default_value = payment_settings[1]
            if len(payment_settings) > 2 and payment_settings[2]:
                self.api_key_input.default_value = payment_settings[2]
    async def on_submit(self, interaction: discord.Interaction):
        try:
            gateway_name = self.gateway_name_input.value
            api_key = self.api_key_input.value
            sales_module = self.bot.get_cog("SalesModule")
            if sales_module:
                sales_module.update_payment_setting(self.guild_id, "payment_gateway", gateway_name)
                sales_module.update_payment_setting(self.guild_id, "payment_gateway_api_key", api_key)
                await interaction.response.send_message(self.emoji_resolver(f":success_icon: Gateway de Pagamento configurado para {gateway_name}!"), ephemeral=True)
            else:
                await interaction.response.send_message(self.emoji_resolver(":error_icon: Módulo de Vendas não encontrado."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class ProductModal(discord.ui.Modal, title="Adicionar/Editar Produto"):
    product_name = discord.ui.TextInput(label="Nome do Produto", placeholder="Ex: Robux 1000", required=True)
    product_description = discord.ui.TextInput(label="Descrição do Produto", style=discord.TextStyle.paragraph, placeholder="Detalhes do produto", required=False)
    product_price = discord.ui.TextInput(label="Preço (R$)", placeholder="Ex: 10.50", required=True)
    product_stock = discord.ui.TextInput(label="Estoque", placeholder="Ex: 100", required=True)
    product_image_url = discord.ui.TextInput(label="URL da Imagem (Opcional)", placeholder="Link da imagem", required=False)
    product_payment_link = discord.ui.TextInput(label="Link de Pagamento (Opcional)", placeholder="Link para compra direta", required=False)
    def __init__(self, db, emoji_resolver, guild_id, product_id=None):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id, self.product_id = db, emoji_resolver, guild_id, product_id
        if product_id:
            product = self.db.fetch_one("SELECT name, description, price, stock, image_url, payment_link FROM products WHERE product_id = %s AND guild_id = %s", (product_id, guild_id))
            if product:
                self.product_name.default_value = product[0]
                self.product_description.default_value = product[1]
                self.product_price.default_value = str(product[2])
                self.product_stock.default_value = str(product[3])
                self.product_image_url.default_value = product[4]
                self.product_payment_link.default_value = product[5]
    async def on_submit(self, interaction: discord.Interaction):
        try:
            name, description = self.product_name.value, self.product_description.value
            price, stock = float(self.product_price.value), int(self.product_stock.value)
            image_url, payment_link = self.product_image_url.value, self.product_payment_link.value
            if image_url and not is_valid_url(image_url):
                return await interaction.response.send_message(self.emoji_resolver(":error_icon: URL da Imagem inválida."), ephemeral=True)
            if payment_link and not is_valid_url(payment_link):
                return await interaction.response.send_message(self.emoji_resolver(":error_icon: URL do Link de Pagamento inválida."), ephemeral=True)
            if self.product_id:
                self.db.execute("UPDATE products SET name = %s, description = %s, price = %s, stock = %s, image_url = %s, payment_link = %s WHERE product_id = %s AND guild_id = %s",
                                (name, description, price, stock, image_url, payment_link, self.product_id, self.guild_id))
                await interaction.response.send_message(self.emoji_resolver(":success_icon: Produto atualizado com sucesso!"), ephemeral=True)
            else:
                self.db.execute("INSERT INTO products (guild_id, name, description, price, stock, image_url, payment_link) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                                (self.guild_id, name, description, price, stock, image_url, payment_link))
                await interaction.response.send_message(self.emoji_resolver(":success_icon: Produto adicionado com sucesso!"), ephemeral=True)
        except ValueError:
            await interaction.response.send_message(self.emoji_resolver(":error_icon: Preço ou Estoque inválido. Use números."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class EditProductModal(discord.ui.Modal, title="Editar Produto Existente"):
    product_id_input = discord.ui.TextInput(label="ID do Produto", placeholder="ID do produto a ser editado", required=True)
    def __init__(self, db, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id = db, emoji_resolver, guild_id
    async def on_submit(self, interaction: discord.Interaction):
        try:
            product_id = int(self.product_id_input.value)
            product = self.db.fetch_one("SELECT product_id FROM products WHERE product_id = %s AND guild_id = %s", (product_id, self.guild_id))
            if not product:
                return await interaction.response.send_message(self.emoji_resolver(":error_icon: Produto não encontrado com este ID."), ephemeral=True)
            await interaction.response.send_modal(ProductModal(self.db, self.emoji_resolver, interaction.guild_id, product_id=product_id))
        except ValueError:
            await interaction.response.send_message(self.emoji_resolver(":error_icon: ID do Produto inválido. Use um número."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class RemoveProductModal(discord.ui.Modal, title="Remover Produto"):
    product_id_input = discord.ui.TextInput(label="ID do Produto", placeholder="ID do produto a ser removido", required=True)
    def __init__(self, db, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.emoji_resolver, self.guild_id = db, emoji_resolver, guild_id
    async def on_submit(self, interaction: discord.Interaction):
        try:
            product_id = int(self.product_id_input.value)
            product = self.db.fetch_one("SELECT product_id FROM products WHERE product_id = %s AND guild_id = %s", (product_id, self.guild_id))
            if not product:
                return await interaction.response.send_message(self.emoji_resolver(":error_icon: Produto não encontrado com este ID."), ephemeral=True)
            self.db.execute("DELETE FROM products WHERE product_id = %s AND guild_id = %s", (product_id, self.guild_id))
            await interaction.response.send_message(self.emoji_resolver(":success_icon: Produto removido com sucesso!"), ephemeral=True)
        except ValueError:
            await interaction.response.send_message(self.emoji_resolver(":error_icon: ID do Produto inválido. Use um número."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class SalesChannelSelectView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=300)
        self.db, self.bot, self.emoji_resolver = db, bot, emoji_resolver
        self.add_item(discord.ui.ChannelSelect(placeholder="Escolha o canal...", channel_types=[discord.ChannelType.text], custom_id="sales_sel"))
    @discord.ui.select(custom_id="sales_sel")
    async def select_channel_callback(self, interaction: discord.Interaction, select: discord.ui.Select):
        channel = self.bot.get_channel(int(select.values[0]))
        custom = self.db.get_custom(interaction.guild_id)
        await interaction.response.send_modal(SalesEmbedModal(channel, self.emoji_resolver, self.bot, custom))

class SalesEmbedModal(discord.ui.Modal, title="Criar Embed de Vendas"):
    product_id_input = discord.ui.TextInput(label="ID do Produto (Opcional)", placeholder="Deixe em branco para embed genérico", required=False)
    product_title = discord.ui.TextInput(label="Título do Produto", placeholder="Ex: Robux & Gamepass", required=True)
    product_description = discord.ui.TextInput(label="Descrição do Produto", style=discord.TextStyle.paragraph, placeholder="Use :emoji: e quebras de linha.", required=True)
    product_banner = discord.ui.TextInput(label="URL do Banner do Produto", placeholder="Link da imagem", required=False)
    section_1_title = discord.ui.TextInput(label="Título da Seção 1", placeholder="Opcional", required=False)
    section_1_content = discord.ui.TextInput(label="Conteúdo da Seção 1", style=discord.TextStyle.paragraph, placeholder="Opcional", required=False)
    section_2_title = discord.ui.TextInput(label="Título da Seção 2", placeholder="Opcional", required=False)
    section_2_content = discord.ui.TextInput(label="Conteúdo da Seção 2", style=discord.TextStyle.paragraph, placeholder="Opcional", required=False)
    how_to_buy_text = discord.ui.TextInput(label="Como Comprar (Texto)", style=discord.TextStyle.paragraph, placeholder="Passos para a compra.", required=False)
    button1_label = discord.ui.TextInput(label="Botão 1 - Texto", placeholder="Ex: Comprar Agora", required=False)
    button1_url = discord.ui.TextInput(label="Botão 1 - URL", placeholder="https://...", required=False)
    button2_label = discord.ui.TextInput(label="Botão 2 - Texto", required=False)
    button2_url = discord.ui.TextInput(label="Botão 2 - URL", required=False)
    button3_label = discord.ui.TextInput(label="Botão 3 - Texto", required=False)
    button3_url = discord.ui.TextInput(label="Botão 3 - URL", required=False)
    def __init__(self, channel, emoji_resolver, bot, custom_config):
        super().__init__()
        self.channel, self.emoji_resolver, self.bot, self.custom_config = channel, emoji_resolver, bot, custom_config
    async def on_submit(self, interaction: discord.Interaction):
        try:
            product = None
            if self.product_id_input.value:
                product_id = int(self.product_id_input.value)
                product = self.bot.db.fetch_one("SELECT name, description, price, stock, image_url, payment_link FROM products WHERE product_id = %s AND guild_id = %s", (product_id, interaction.guild_id))
                if not product:
                    return await interaction.response.send_message(self.emoji_resolver(":error_icon: Produto não encontrado com este ID."), ephemeral=True)
            for url_value in [self.product_banner.value, self.button1_url.value, self.button2_url.value, self.button3_url.value]:
                if url_value and not is_valid_url(url_value):
                    return await interaction.response.send_message(self.emoji_resolver(":error_icon: URL inválida."), ephemeral=True)
            dominant_color_hex = self.custom_config[4] if self.custom_config and len(self.custom_config) > 4 and self.custom_config[4] else "00A2FF"
            kyron_color = get_kyron_color(dominant_color_hex)
            title_value = self.product_title.value if self.product_title.value else (product[0] if product else "")
            description_value = self.product_description.value if self.product_description.value else (product[1] if product else "")
            banner_value = self.product_banner.value if self.product_banner.value else (product[4] if product else "")
            how_to_buy_value = self.how_to_buy_text.value if self.how_to_buy_text.value else (f"Preço: R${product[2]:.2f}\nEstoque: {product[3]}\nLink de Pagamento: {product[5] or 'N/A'}" if product else "")
            embed = discord.Embed(title=self.emoji_resolver(f":sales_icon: {get_nitro_font(title_value)}"), description=self.emoji_resolver(description_value), color=kyron_color)
            if banner_value: embed.set_image(url=banner_value)
            if self.section_1_title.value and self.section_1_content.value: embed.add_field(name=self.emoji_resolver(self.section_1_title.value), value=self.emoji_resolver(self.section_1_content.value), inline=False)
            if self.section_2_title.value and self.section_2_content.value: embed.add_field(name=self.emoji_resolver(self.section_2_title.value), value=self.emoji_resolver(self.section_2_content.value), inline=False)
            if how_to_buy_value: embed.add_field(name=self.emoji_resolver(":cart_icon: Como Comprar:"), value=self.emoji_resolver(how_to_buy_value), inline=False)
            view = discord.ui.View()
            if self.button1_label.value and self.button1_url.value: view.add_item(discord.ui.Button(label=self.button1_label.value, url=self.button1_url.value))
            if self.button2_label.value and self.button2_url.value: view.add_item(discord.ui.Button(label=self.button2_label.value, url=self.button2_url.value))
            if self.button3_label.value and self.button3_url.value: view.add_item(discord.ui.Button(label=self.button3_label.value, url=self.button3_url.value))
            if self.channel:
                await self.channel.send(embed=embed, view=view if len(view.children) > 0 else None)
                await interaction.response.send_message(self.emoji_resolver(f":success_icon: Embed enviado para {self.channel.mention}!"), ephemeral=True)
            else:
                await interaction.response.send_message(self.emoji_resolver(":error_icon: Canal não encontrado."), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class SalesMessageEditorModal(discord.ui.Modal, title="Editar Embed de Vendas Existente"):
    message_id = discord.ui.TextInput(label="ID da Mensagem", placeholder="Cole o ID", required=True)
    product_title = discord.ui.TextInput(label="Novo Título", required=False)
    product_description = discord.ui.TextInput(label="Nova Descrição", style=discord.TextStyle.paragraph, required=False)
    product_banner = discord.ui.TextInput(label="Nova URL do Banner", required=False)
    section_1_title = discord.ui.TextInput(label="Seção 1 Título", required=False)
    section_1_content = discord.ui.TextInput(label="Seção 1 Conteúdo", style=discord.TextStyle.paragraph, required=False)
    section_2_title = discord.ui.TextInput(label="Seção 2 Título", required=False)
    section_2_content = discord.ui.TextInput(label="Seção 2 Conteúdo", style=discord.TextStyle.paragraph, required=False)
    how_to_buy_text = discord.ui.TextInput(label="Como Comprar", style=discord.TextStyle.paragraph, required=False)
    def __init__(self, bot, emoji_resolver, custom_config):
        super().__init__()
        self.bot, self.emoji_resolver, self.custom_config = bot, emoji_resolver, custom_config
    async def on_submit(self, interaction: discord.Interaction):
        try:
            message_id = int(self.message_id.value)
            message = await interaction.channel.fetch_message(message_id)
            if not message.embeds: return await interaction.response.send_message(self.emoji_resolver(":error_icon: Mensagem não possui embed."), ephemeral=True)
            original_embed = message.embeds[0]
            dominant_color_hex = self.custom_config[4] if self.custom_config and len(self.custom_config) > 4 and self.custom_config[4] else "00A2FF"
            embed_to_send = discord.Embed(
                title=self.emoji_resolver(self.product_title.value) if self.product_title.value else original_embed.title,
                description=self.emoji_resolver(self.product_description.value) if self.product_description.value else original_embed.description,
                color=get_kyron_color(dominant_color_hex)
            )
            if self.product_banner.value: embed_to_send.set_image(url=self.product_banner.value)
            elif original_embed.image: embed_to_send.set_image(url=original_embed.image.url)
            # Simplificado: substitui campos se fornecidos
            if self.section_1_title.value and self.section_1_content.value: embed_to_send.add_field(name=self.emoji_resolver(self.section_1_title.value), value=self.emoji_resolver(self.section_1_content.value), inline=False)
            if self.section_2_title.value and self.section_2_content.value: embed_to_send.add_field(name=self.emoji_resolver(self.section_2_title.value), value=self.emoji_resolver(self.section_2_content.value), inline=False)
            if self.how_to_buy_text.value: embed_to_send.add_field(name=self.emoji_resolver(":cart_icon: Como Comprar:"), value=self.emoji_resolver(self.how_to_buy_text.value), inline=False)
            await message.edit(embed=embed_to_send)
            await interaction.response.send_message(self.emoji_resolver(":success_icon: Embed editado com sucesso!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro inesperado: {e}"), ephemeral=True)

class TicketMainView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=900)
        self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver = db, bot, emoji_resolver, component_emoji_resolver
    @discord.ui.button(label="Criar Painel de Tickets", style=discord.ButtonStyle.green, emoji='🎫', custom_id="create_ticket_panel")
    async def create_ticket_panel_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        custom = self.db.get_custom(interaction.guild_id)
        dominant_color_hex = custom[4] if custom and len(custom) > 4 and custom[4] else "00A2FF"
        embed = discord.Embed(title=self.emoji_resolver(f":ticket_icon: {get_nitro_font('ABRIR UM TICKET')}"), description=f"{get_clean_divider()}\nClique no botão abaixo para abrir um ticket.\n{get_clean_divider()}", color=get_kyron_color(dominant_color_hex))
        await interaction.channel.send(embed=embed, view=OpenTicketView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))
        await interaction.response.send_message(self.emoji_resolver(":success_icon: Painel de tickets criado!"), ephemeral=True)
    @discord.ui.button(label="Configurar Categoria", style=discord.ButtonStyle.primary, emoji='🗂️', custom_id="set_ticket_category")
    async def set_ticket_category_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketCategoryModal(self.db, self.bot, self.emoji_resolver, interaction.guild_id))

class OpenTicketView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=None)
        self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver = db, bot, emoji_resolver, component_emoji_resolver
    @discord.ui.button(label="Abrir Ticket", style=discord.ButtonStyle.primary, emoji='🎫', custom_id="open_ticket")
    async def open_ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(TicketTopicModal(self.db, self.bot, self.emoji_resolver, interaction.guild_id, interaction.user.id))

class TicketTopicModal(discord.ui.Modal, title="Abrir Ticket"):
    topic_input = discord.ui.TextInput(label="Assunto do Ticket", required=True)
    def __init__(self, db, bot, emoji_resolver, guild_id, user_id):
        super().__init__()
        self.db, self.bot, self.emoji_resolver, self.guild_id, self.user_id = db, bot, emoji_resolver, guild_id, user_id
    async def on_submit(self, interaction: discord.Interaction):
        try:
            topic = self.topic_input.value
            sales_module = self.bot.get_cog("SalesModule")
            ticket_settings = sales_module.get_ticket_settings(self.guild_id)
            category_id = int(ticket_settings[0]) if ticket_settings else None
            if not category_id: return await interaction.response.send_message(self.emoji_resolver(":error_icon: Categoria não configurada."), ephemeral=True)
            category = interaction.guild.get_channel(category_id)
            overwrites = {interaction.guild.default_role: discord.PermissionOverwrite(view_channel=False), interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True), interaction.guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True)}
            ticket_channel = await interaction.guild.create_text_channel(name=f"ticket-{interaction.user.name}", category=category, overwrites=overwrites, topic=topic)
            self.db.execute("INSERT INTO tickets (guild_id, user_id, channel_id, topic) VALUES (%s, %s, %s, %s)", (self.guild_id, self.user_id, ticket_channel.id, topic))
            embed = discord.Embed(title=self.emoji_resolver(f":ticket_icon: {get_nitro_font('TICKET ABERTO')}"), description=f"Olá {interaction.user.mention}, seu ticket foi aberto!\n**Assunto:** {topic}", color=get_kyron_color("00A2FF"))
            await ticket_channel.send(embed=embed, view=TicketControlView(self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver))
            await interaction.response.send_message(self.emoji_resolver(f":success_icon: Ticket aberto em {ticket_channel.mention}!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro: {e}"), ephemeral=True)

class TicketControlView(discord.ui.View):
    def __init__(self, db, bot, emoji_resolver, component_emoji_resolver):
        super().__init__(timeout=None)
        self.db, self.bot, self.emoji_resolver, self.component_emoji_resolver = db, bot, emoji_resolver, component_emoji_resolver
    @discord.ui.button(label="Fechar Ticket", style=discord.ButtonStyle.red, emoji='🔒', custom_id="close_ticket")
    async def close_ticket_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        try:
            ticket = self.db.fetch_one("SELECT ticket_id FROM tickets WHERE channel_id = %s", (interaction.channel_id,))
            if not ticket: return await interaction.response.send_message(self.emoji_resolver(":error_icon: Ticket inválido."), ephemeral=True)
            self.db.execute("UPDATE tickets SET status = %s WHERE ticket_id = %s", ("closed", ticket[0]))
            await interaction.channel.send(self.emoji_resolver(":success_icon: Ticket fechado."))
            await interaction.channel.edit(name=f"closed-{interaction.channel.name}")
            await interaction.response.send_message(self.emoji_resolver(":success_icon: Fechado!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro: {e}"), ephemeral=True)

class TicketCategoryModal(discord.ui.Modal, title="Configurar Categoria de Tickets"):
    category_id_input = discord.ui.TextInput(label="ID da Categoria", required=True)
    def __init__(self, db, bot, emoji_resolver, guild_id):
        super().__init__()
        self.db, self.bot, self.emoji_resolver, self.guild_id = db, bot, emoji_resolver, guild_id
    async def on_submit(self, interaction: discord.Interaction):
        try:
            category_id = int(self.category_id_input.value)
            sales_module = self.bot.get_cog("SalesModule")
            if sales_module:
                sales_module.update_ticket_setting(self.guild_id, "ticket_category_id", str(category_id))
                await interaction.response.send_message(self.emoji_resolver(":success_icon: Categoria configurada!"), ephemeral=True)
        except Exception as e:
            await interaction.response.send_message(self.emoji_resolver(f":error_icon: Erro: {e}"), ephemeral=True)

async def setup(bot):
    if not hasattr(bot, 'http_session'): bot.http_session = aiohttp.ClientSession()
    await bot.add_cog(SalesModule(bot))
