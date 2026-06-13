-- Configurações Gerais
CREATE TABLE IF NOT EXISTS guild_configs (
    guild_id INTEGER PRIMARY KEY,
    welcome_channel_id INTEGER,
    leave_channel_id INTEGER,
    rules_channel_id INTEGER,
    logs_channel_id INTEGER,
    updates_channel_id INTEGER,
    welcome_message TEXT DEFAULT 'Olá {user}, bem-vindo ao {guild}!',
    leave_message TEXT DEFAULT '{user} saiu do servidor.',
    auto_role_id INTEGER,
    admin_role_id INTEGER,
    prefix TEXT DEFAULT '!'
);

-- Customização Visual (SaaS)
CREATE TABLE IF NOT EXISTS bot_customization (
    guild_id INTEGER PRIMARY KEY,
    bot_name TEXT,
    bot_avatar_url TEXT,
    bot_banner_url TEXT,
    embed_color INTEGER DEFAULT 3447003, -- Blue
    custom_footer TEXT DEFAULT 'Powered by Promisse'
);

-- Sistema de Vendas
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER,
    name TEXT,
    description TEXT,
    price REAL,
    stock TEXT DEFAULT '[]', -- JSON list
    category TEXT,
    role_reward_id INTEGER -- Cargo dado após a compra
);

-- Cupons
CREATE TABLE IF NOT EXISTS coupons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER,
    code TEXT,
    discount REAL,
    is_percentage BOOLEAN,
    max_uses INTEGER,
    current_uses INTEGER DEFAULT 0,
    product_id INTEGER -- NULL para geral
);

-- Updates / Changelog
CREATE TABLE IF NOT EXISTS bot_updates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER,
    title TEXT,
    content TEXT,
    version TEXT,
    posted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
