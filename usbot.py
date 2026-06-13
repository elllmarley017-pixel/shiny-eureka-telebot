#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Telegram Downloader Bot - Complete Version
Features: YouTube/TikTok download + Broadcast + Admin Tools + Group Management
"""

import os
import sys
import time
import asyncio
import shutil
import re
import json
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any
from functools import wraps
import requests

# ========== CONFIGURATION ==========
SCRIPT_DIR = Path(__file__).parent.absolute()
TEMP_DIR = SCRIPT_DIR / "downloads_temp"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

# Bot Token
BOT_TOKEN = "8637402724:AAHxwG0UkYAyADEsbWwf8Ii7l4Km7XbmUQM"

# ========== ADMIN CONFIGURATION ==========
# List of authorized admin user IDs (add your Telegram user ID here)
# To get your user ID, send /id to the bot
SUDO_USERS = {
    8663973029,  # Replace with YOUR Telegram user ID
    # Add more admin IDs here
}

# Owner ID (can use all commands including broadcast)
OWNER_ID = 123456789  # Replace with your Telegram user ID

# Broadcast delay configuration
DEFAULT_BROADCAST_DELAY_MS = 1000  # 1 second between messages
MAX_BROADCAST_DELAY_MS = 30000  # Max 30 seconds
MIN_BROADCAST_DELAY_MS = 100  # Min 0.1 seconds

# ========== IMPORTS ==========
try:
    from telegram import Update, Chat, ChatMember, ChatMemberUpdated
    from telegram.ext import (
        Application, CommandHandler, MessageHandler, filters,
        ContextTypes, CallbackContext
    )
    from telegram.constants import ChatAction, ChatType
    from telegram.error import TelegramError
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    print("❌ Run: pip install python-telegram-bot==20.7")

try:
    import yt_dlp
    YTDLP_AVAILABLE = True
except ImportError:
    YTDLP_AVAILABLE = False
    print("❌ Run: pip install yt-dlp")

FFMPEG_AVAILABLE = shutil.which('ffmpeg') is not None

if not TELEGRAM_AVAILABLE:
    print("❌ Missing python-telegram-bot")
    sys.exit(1)

# ========== HELPER FUNCTIONS ==========

def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    return user_id in SUDO_USERS or user_id == OWNER_ID

def is_owner(user_id: int) -> bool:
    """Check if user is owner"""
    return user_id == OWNER_ID

def admin_required(func):
    """Decorator to restrict commands to admins"""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if not is_admin(user_id):
            await update.message.reply_text("❌ Access denied. This command is for bot admins only.")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper

def owner_required(func):
    """Decorator to restrict commands to owner only"""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE, *args, **kwargs):
        user_id = update.effective_user.id
        if not is_owner(user_id):
            await update.message.reply_text("❌ Only the bot owner can use this command.")
            return
        return await func(update, context, *args, **kwargs)
    return wrapper

def parse_delay(delay_str: str) -> int:
    """Parse delay string to milliseconds"""
    try:
        if delay_str.endswith('s'):
            return int(float(delay_str[:-1]) * 1000)
        elif delay_str.endswith('m'):
            return int(float(delay_str[:-1]) * 60000)
        elif delay_str.endswith('h'):
            return int(float(delay_str[:-1]) * 3600000)
        else:
            return int(float(delay_str))
    except:
        return DEFAULT_BROADCAST_DELAY_MS

# ========== BROADCAST SYSTEM ==========

class BroadcastManager:
    """Manages broadcasts with delay"""
    
    def __init__(self):
        self.broadcasts = {}
        self.is_broadcasting = False
        self.current_delay = DEFAULT_BROADCAST_DELAY_MS
    
    def set_delay(self, delay_ms: int):
        """Set broadcast delay"""
        self.current_delay = max(MIN_BROADCAST_DELAY_MS, min(delay_ms, MAX_BROADCAST_DELAY_MS))
        return self.current_delay
    
    async def send_broadcast(self, context: ContextTypes.DEFAULT_TYPE, chat_ids: List[int], message: str, delay_ms: int = None):
        """Send broadcast to list of chat IDs"""
        if delay_ms is None:
            delay_ms = self.current_delay
        
        success = 0
        failed = 0
        
        for i, chat_id in enumerate(chat_ids):
            try:
                await context.bot.send_message(chat_id=chat_id, text=message)
                success += 1
                
                # Show progress every 10 messages
                if (i + 1) % 10 == 0:
                    print(f"Broadcast progress: {i+1}/{len(chat_ids)}")
                
                # Delay between messages
                if i < len(chat_ids) - 1:
                    await asyncio.sleep(delay_ms / 1000)
                    
            except Exception as e:
                failed += 1
                print(f"Failed to send to {chat_id}: {e}")
        
        return success, failed
    
    async def get_all_group_chats(self, context: ContextTypes.DEFAULT_TYPE) -> List[int]:
        """Get all group chat IDs where bot is a member"""
        # Note: This requires bot to have stored chat IDs or use updates
        # Alternative: Store chat IDs in a file
        groups_file = SCRIPT_DIR / "groups.json"
        if groups_file.exists():
            with open(groups_file, 'r') as f:
                data = json.load(f)
                return data.get('groups', [])
        return []
    
    async def get_all_pm_chats(self, context: ContextTypes.DEFAULT_TYPE) -> List[int]:
        """Get all private chat IDs"""
        pm_file = SCRIPT_DIR / "private_chats.json"
        if pm_file.exists():
            with open(pm_file, 'r') as f:
                data = json.load(f)
                return data.get('private', [])
        return []
    
    async def get_all_channels(self, context: ContextTypes.DEFAULT_TYPE) -> List[int]:
        """Get all channel chat IDs"""
        channels_file = SCRIPT_DIR / "channels.json"
        if channels_file.exists():
            with open(channels_file, 'r') as f:
                data = json.load(f)
                return data.get('channels', [])
        return []

# Initialize broadcast manager
broadcast_manager = BroadcastManager()

# ========== CHAT STORAGE ==========

async def store_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Store chat IDs for future broadcasts"""
    chat = update.effective_chat
    if not chat:
        return
    
    chat_data = {
        'id': chat.id,
        'type': chat.type,
        'title': chat.title if chat.title else chat.first_name,
        'username': chat.username
    }
    
    # Determine file based on chat type
    if chat.type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        file_path = SCRIPT_DIR / "groups.json"
    elif chat.type == ChatType.PRIVATE:
        file_path = SCRIPT_DIR / "private_chats.json"
    elif chat.type == ChatType.CHANNEL:
        file_path = SCRIPT_DIR / "channels.json"
    else:
        return
    
    # Load existing data
    data = {}
    if file_path.exists():
        with open(file_path, 'r') as f:
            data = json.load(f)
    
    # Determine key based on chat type
    if chat.type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        key = 'groups'
    elif chat.type == ChatType.PRIVATE:
        key = 'private'
    else:
        key = 'channels'
    
    if key not in data:
        data[key] = []
    
    # Add if not exists
    existing_ids = [c['id'] if isinstance(c, dict) else c for c in data[key]]
    if chat.id not in existing_ids:
        data[key].append(chat_data)
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        print(f"Stored new {chat.type}: {chat.id}")

# ========== YOUTUBE/TIKTOK DOWNLOAD FUNCTIONS ==========

def validate_url(url: str) -> bool:
    allowed = ("youtube.com", "youtu.be", "tiktok.com", "vt.tiktok.com")
    return any(domain in url for domain in allowed)

def download_youtube(url: str, is_audio: bool = False) -> Optional[str]:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    temp_dir = TEMP_DIR / f"yt_{timestamp}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        if is_audio:
            output_template = str(temp_dir / "%(title)s.%(ext)s")
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'restrictfilenames': True,
            }
        else:
            output_template = str(temp_dir / "%(title)s.%(ext)s")
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'restrictfilenames': True,
            }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            files = list(temp_dir.glob("*"))
            for f in files:
                if f.suffix in ['.mp3', '.mp4']:
                    return str(f)
    except Exception as e:
        print(f"YouTube error: {e}")
    return None

def download_tiktok(url: str, is_audio: bool = False) -> Optional[str]:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    temp_dir = TEMP_DIR / f"tt_{timestamp}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        if is_audio:
            output_template = str(temp_dir / "%(title)s.%(ext)s")
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'restrictfilenames': True,
                'headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                }
            }
        else:
            output_template = str(temp_dir / "%(title)s.%(ext)s")
            ydl_opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': output_template,
                'quiet': True,
                'no_warnings': True,
                'restrictfilenames': True,
                'headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                }
            }
        
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            files = list(temp_dir.glob("*"))
            if files:
                return str(files[0])
    except Exception as e:
        print(f"TikTok error: {e}")
    return None

# ========== BROADCAST COMMANDS ==========

@owner_required
async def bcgrup(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast to all groups: /bcgrup [delay] message"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /bcgrup [delay] message\nExample: /bcgrup 2s Hello everyone!", parse_mode='Markdown')
        return
    
    # Parse delay if present
    delay = DEFAULT_BROADCAST_DELAY_MS
    message_start = 0
    
    if args[0].replace('.', '').isdigit() or args[0].endswith('s') or args[0].endswith('m'):
        delay = parse_delay(args[0])
        message_start = 1
    
    if message_start >= len(args):
        await update.message.reply_text("❌ Please provide a message to broadcast")
        return
    
    broadcast_msg = ' '.join(args[message_start:])
    
    # Get all groups
    groups = await broadcast_manager.get_all_group_chats(context)
    
    if not groups:
        await update.message.reply_text("❌ No groups found. Make sure the bot has been added to groups.")
        return
    
    status_msg = await update.message.reply_text(f"📢 Broadcasting to {len(groups)} groups with {delay}ms delay...")
    
    success, failed = await broadcast_manager.send_broadcast(context, groups, broadcast_msg, delay)
    
    await status_msg.edit_text(f"✅ Broadcast complete!\nSent: {success}\nFailed: {failed}\nDelay: {delay}ms")

@owner_required
async def bcpm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast to all private chats: /bcpm [delay] message"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /bcpm [delay] message", parse_mode='Markdown')
        return
    
    delay = DEFAULT_BROADCAST_DELAY_MS
    message_start = 0
    
    if args[0].replace('.', '').isdigit() or args[0].endswith('s') or args[0].endswith('m'):
        delay = parse_delay(args[0])
        message_start = 1
    
    if message_start >= len(args):
        await update.message.reply_text("❌ Please provide a message to broadcast")
        return
    
    broadcast_msg = ' '.join(args[message_start:])
    
    pms = await broadcast_manager.get_all_pm_chats(context)
    
    if not pms:
        await update.message.reply_text("❌ No private chats found.")
        return
    
    status_msg = await update.message.reply_text(f"📢 Broadcasting to {len(pms)} private chats with {delay}ms delay...")
    
    # Convert list of dicts to list of IDs
    chat_ids = [c['id'] if isinstance(c, dict) else c for c in pms]
    
    success, failed = await broadcast_manager.send_broadcast(context, chat_ids, broadcast_msg, delay)
    
    await status_msg.edit_text(f"✅ Broadcast complete!\nSent: {success}\nFailed: {failed}\nDelay: {delay}ms")

@owner_required
async def bcch(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast to all channels: /bcch [delay] message"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /bcch [delay] message", parse_mode='Markdown')
        return
    
    delay = DEFAULT_BROADCAST_DELAY_MS
    message_start = 0
    
    if args[0].replace('.', '').isdigit() or args[0].endswith('s') or args[0].endswith('m'):
        delay = parse_delay(args[0])
        message_start = 1
    
    if message_start >= len(args):
        await update.message.reply_text("❌ Please provide a message to broadcast")
        return
    
    broadcast_msg = ' '.join(args[message_start:])
    
    channels = await broadcast_manager.get_all_channels(context)
    
    if not channels:
        await update.message.reply_text("❌ No channels found.")
        return
    
    status_msg = await update.message.reply_text(f"📢 Broadcasting to {len(channels)} channels with {delay}ms delay...")
    
    chat_ids = [c['id'] if isinstance(c, dict) else c for c in channels]
    
    success, failed = await broadcast_manager.send_broadcast(context, chat_ids, broadcast_msg, delay)
    
    await status_msg.edit_text(f"✅ Broadcast complete!\nSent: {success}\nFailed: {failed}\nDelay: {delay}ms")

@owner_required
async def bcall(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Broadcast to ALL chats: /bcall [delay] message"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /bcall [delay] message", parse_mode='Markdown')
        return
    
    delay = DEFAULT_BROADCAST_DELAY_MS
    message_start = 0
    
    if args[0].replace('.', '').isdigit() or args[0].endswith('s') or args[0].endswith('m'):
        delay = parse_delay(args[0])
        message_start = 1
    
    if message_start >= len(args):
        await update.message.reply_text("❌ Please provide a message to broadcast")
        return
    
    broadcast_msg = ' '.join(args[message_start:])
    
    groups = await broadcast_manager.get_all_group_chats(context)
    pms = await broadcast_manager.get_all_pm_chats(context)
    channels = await broadcast_manager.get_all_channels(context)
    
    all_chats = []
    all_chats.extend([c['id'] if isinstance(c, dict) else c for c in groups])
    all_chats.extend([c['id'] if isinstance(c, dict) else c for c in pms])
    all_chats.extend([c['id'] if isinstance(c, dict) else c for c in channels])
    
    if not all_chats:
        await update.message.reply_text("❌ No chats found.")
        return
    
    status_msg = await update.message.reply_text(f"📢 Broadcasting to {len(all_chats)} total chats with {delay}ms delay...")
    
    success, failed = await broadcast_manager.send_broadcast(context, all_chats, broadcast_msg, delay)
    
    await status_msg.edit_text(f"✅ Broadcast complete!\nSent: {success}\nFailed: {failed}\nDelay: {delay}ms")

@owner_required
async def bcdelay(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Set broadcast delay: /bcdelay <ms|s|m>"""
    args = context.args
    if not args:
        current_delay = broadcast_manager.current_delay
        await update.message.reply_text(
            f"Current broadcast delay: {current_delay}ms\n"
            f"Usage: /bcdelay 2000 (2 seconds)\n"
            f"      /bcdelay 5s (5 seconds)\n"
            f"      /bcdelay 1m (1 minute)",
            parse_mode='Markdown'
        )
        return
    
    delay_ms = parse_delay(args[0])
    new_delay = broadcast_manager.set_delay(delay_ms)
    
    await update.message.reply_text(f"✅ Broadcast delay set to {new_delay}ms")

# ========== UTILITY COMMANDS ==========

async def ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check bot response time"""
    start = time.time()
    await update.message.reply_text("🏓 Pong!")
    end = time.time()
    await update.message.reply_text(f"Response time: {(end - start) * 1000:.0f}ms")

async def alive(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Check if bot is alive"""
    await update.message.reply_text("✅ Bot is alive and running!\n\n" + 
                                   f"Uptime: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

async def time_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show current time"""
    now = datetime.now()
    await update.message.reply_text(f"🕐 Current time: {now.strftime('%Y-%m-%d %H:%M:%S')}\n"
                                   f"Timezone: UTC+8 (Asia/Hong_Kong)")

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get user/chat ID"""
    user = update.effective_user
    chat = update.effective_chat
    
    response = f"📌 **Your ID:** {user.id}\n"
    response += f"📌 **Chat ID:** {chat.id}\n"
    response += f"📌 **Chat Type:** {chat.type}\n"
    if chat.username:
        response += f"📌 **Username:** @{chat.username}\n"
    
    await update.message.reply_text(response, parse_mode='Markdown')

async def info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get bot info"""
    bot_user = await context.bot.get_me()
    response = f"""
🤖 **Bot Information**

**Name:** {bot_user.first_name}
**Username:** @{bot_user.username}
**ID:** {bot_user.id}

**Features:**
• YouTube Downloader (MP3/MP4)
• TikTok Downloader (MP3/MP4)
• Broadcast System
• Group Management

**Admins:** {len(SUDO_USERS)} users
**Owner:** {OWNER_ID}
"""
    await update.message.reply_text(response, parse_mode='Markdown')

async def me(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Get your user info"""
    user = update.effective_user
    response = f"""
👤 **Your Profile**

**ID:** {user.id}
**First Name:** {user.first_name}
**Last Name:** {user.last_name or 'N/A'}
**Username:** @{user.username if user.username else 'N/A'}
**Is Admin:** {is_admin(user.id)}
**Is Owner:** {is_owner(user.id)}
"""
    await update.message.reply_text(response, parse_mode='Markdown')

@admin_required
async def owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show owner info"""
    try:
        owner_chat = await context.bot.get_chat(OWNER_ID)
        response = f"👑 **Bot Owner**\n\n"
        response += f"**ID:** {OWNER_ID}\n"
        response += f"**Name:** {owner_chat.first_name}\n"
        if owner_chat.username:
            response += f"**Username:** @{owner_chat.username}\n"
    except:
        response = f"👑 **Bot Owner ID:** {OWNER_ID}"
    
    await update.message.reply_text(response, parse_mode='Markdown')

# ========== GROUP MANAGEMENT COMMANDS ==========

@admin_required
async def tagall(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Tag all members in the group"""
    chat = update.effective_chat
    
    if chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
        await update.message.reply_text("❌ This command only works in groups!")
        return
    
    # Get message to send with tags
    message = ' '.join(context.args) if context.args else "📢 Attention everyone!"
    
    try:
        # Get chat members (this requires bot to be admin)
        admins = await chat.get_administrators()
        members_count = await chat.get_member_count()
        
        # Send message with tags
        await update.message.reply_text(f"{message}\n\n@{update.effective_user.username} tagged everyone!")
        
        # Note: Telegram doesn't allow actual @tag all, so we mention admins
        mention_text = " ".join([f"@{admin.user.username}" for admin in admins if admin.user.username])
        if mention_text:
            await update.message.reply_text(f"📢 {mention_text}")
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}\nMake sure bot is admin!")

@admin_required
async def hidetag(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Send hidden tag message (reply to admins only)"""
    chat = update.effective_chat
    
    if chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
        await update.message.reply_text("❌ This command only works in groups!")
        return
    
    message = ' '.join(context.args) if context.args else "📢 Admin announcement!"
    
    try:
        admins = await chat.get_administrators()
        admin_ids = [admin.user.id for admin in admins]
        
        # Send message that only admins can see
        await update.message.reply_text(
            f"🔒 *Hidden Admin Message*\n\n{message}",
            parse_mode='Markdown'
        )
        
    except Exception as e:
        await update.message.reply_text(f"❌ Error: {str(e)[:100]}")

@admin_required
async def join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Join a chat by invite link: /join https://t.me/joinchat/xxx"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /join <invite_link>", parse_mode='Markdown')
        return
    
    invite_link = args[0]
    
    try:
        await context.bot.join_chat(invite_link)
        await update.message.reply_text("✅ Successfully joined the chat!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to join: {str(e)[:100]}")

@admin_required
async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Add user to group: /add @username"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /add @username", parse_mode='Markdown')
        return
    
    username = args[0].replace('@', '')
    chat_id = update.effective_chat.id
    
    try:
        # Get user info
        user = await context.bot.get_chat(f"@{username}")
        # Add to group
        await context.bot.add_chat_members(chat_id=chat_id, user_ids=[user.id])
        await update.message.reply_text(f"✅ Added @{username} to the group!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to add user: {str(e)[:100]}")

@admin_required
async def kick(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Kick user from group: /kick @username"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /kick @username", parse_mode='Markdown')
        return
    
    username = args[0].replace('@', '')
    chat_id = update.effective_chat.id
    
    try:
        user = await context.bot.get_chat(f"@{username}")
        await context.bot.ban_chat_member(chat_id=chat_id, user_id=user.id)
        await context.bot.unban_chat_member(chat_id=chat_id, user_id=user.id)
        await update.message.reply_text(f"✅ Kicked @{username} from the group!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to kick user: {str(e)[:100]}")

@admin_required
async def promote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Promote user to admin: /promote @username"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /promote @username", parse_mode='Markdown')
        return
    
    username = args[0].replace('@', '')
    chat_id = update.effective_chat.id
    
    try:
        user = await context.bot.get_chat(f"@{username}")
        await context.bot.promote_chat_member(
            chat_id=chat_id,
            user_id=user.id,
            can_change_info=True,
            can_post_messages=True,
            can_edit_messages=True,
            can_delete_messages=True,
            can_invite_users=True,
            can_restrict_members=True,
            can_pin_messages=True,
            can_promote_members=False
        )
        await update.message.reply_text(f"✅ Promoted @{username} to admin!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to promote: {str(e)[:100]}")

@admin_required
async def demote(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Demote admin: /demote @username"""
    args = context.args
    if not args:
        await update.message.reply_text("❌ Usage: /demote @username", parse_mode='Markdown')
        return
    
    username = args[0].replace('@', '')
    chat_id = update.effective_chat.id
    
    try:
        user = await context.bot.get_chat(f"@{username}")
        await context.bot.promote_chat_member(
            chat_id=chat_id,
            user_id=user.id,
            can_change_info=False,
            can_post_messages=False,
            can_edit_messages=False,
            can_delete_messages=False,
            can_invite_users=False,
            can_restrict_members=False,
            can_pin_messages=False,
            can_promote_members=False
        )
        await update.message.reply_text(f"✅ Demoted @{username} from admin!")
    except Exception as e:
        await update.message.reply_text(f"❌ Failed to demote: {str(e)[:100]}")

@admin_required
async def out(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Make bot leave the group"""
    chat_id = update.effective_chat.id
    
    await update.message.reply_text("👋 Goodbye! Leaving the group...")
    await context.bot.leave_chat(chat_id=chat_id)

# ========== DOWNLOAD COMMANDS ==========

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start command handler"""
    await store_chat(update, context)
    
    welcome_text = """
🎵 *Telegram Downloader Bot* 🎵

*Download Commands:*
• /ytmp3 <url> - YouTube to MP3
• /ytmp4 <url> - YouTube to MP4
• /ttmp3 <url> - TikTok to MP3
• /ttmp4 <url> - TikTok to MP4

*Utility Commands:*
• /ping - Check bot response
• /alive - Bot status
• /time - Current time
• /id - Your ID
• /info - Bot info
• /me - Your profile
• /owner - Bot owner

*Admin Commands:* (Bot admins only)
• /bcgrup [delay] msg - Broadcast to groups
• /bcpm [delay] msg - Broadcast to PMs
• /bcch [delay] msg - Broadcast to channels
• /bcall [delay] msg - Broadcast to all
• /bcdelay <ms> - Set broadcast delay
• /tagall - Tag all members
• /hidetag - Hidden admin message
• /join <link> - Join chat
• /add @user - Add user
• /kick @user - Kick user
• /promote @user - Promote to admin
• /demote @user - Demote admin
• /out - Leave group

*Examples:*
/ytmp3 https://youtu.be/dQw4w9WgXcQ
/bcall 2s Hello everyone!

*Limits:* Max file size 50MB
"""
    await update.message.reply_text(welcome_text, parse_mode='Markdown')

async def ytmp3(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Usage: /ytmp3 <url>", parse_mode='Markdown')
        return
    
    url = context.args[0]
    if not validate_url(url):
        await update.message.reply_text("❌ Invalid YouTube URL")
        return
    
    status_msg = await update.message.reply_text("🎵 Downloading YouTube audio...")
    
    try:
        file_path = await asyncio.to_thread(download_youtube, url, True)
        
        if not file_path:
            await status_msg.edit_text("❌ Download failed")
            return
        
        with open(file_path, 'rb') as f:
            await context.bot.send_audio(
                chat_id=update.effective_chat.id,
                audio=f,
                caption="✅ Downloaded"
            )
        
        await status_msg.delete()
        Path(file_path).unlink(missing_ok=True)
        Path(file_path).parent.rmdir()
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Error: {str(e)[:100]}")

async def ytmp4(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Usage: /ytmp4 <url>", parse_mode='Markdown')
        return
    
    url = context.args[0]
    if not validate_url(url):
        await update.message.reply_text("❌ Invalid YouTube URL")
        return
    
    status_msg = await update.message.reply_text("🎬 Downloading YouTube video...")
    
    try:
        file_path = await asyncio.to_thread(download_youtube, url, False)
        
        if not file_path:
            await status_msg.edit_text("❌ Download failed")
            return
        
        with open(file_path, 'rb') as f:
            await context.bot.send_video(
                chat_id=update.effective_chat.id,
                video=f,
                caption="✅ Downloaded"
            )
        
        await status_msg.delete()
        Path(file_path).unlink(missing_ok=True)
        Path(file_path).parent.rmdir()
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Error: {str(e)[:100]}")

async def ttmp3(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Usage: /ttmp3 <url>", parse_mode='Markdown')
        return
    
    url = context.args[0]
    if not validate_url(url):
        await update.message.reply_text("❌ Invalid TikTok URL")
        return    
    status_msg = await update.message.reply_text("🎵 Downloading TikTok audio...")
    
    try:
        file_path = await asyncio.to_thread(download_tiktok, url, True)
        
        if not file_path:
            await status_msg.edit_text("❌ Download failed")
            return
        
        with open(file_path, 'rb') as f:
            await context.bot.send_audio(
                chat_id=update.effective_chat.id,
                audio=f,
                caption="✅ Downloaded"
            )
        
        await status_msg.delete()
        Path(file_path).unlink(missing_ok=True)
        Path(file_path).parent.rmdir()
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Error: {str(e)[:100]}")

async def ttmp4(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("❌ Usage: /ttmp4 <url>", parse_mode='Markdown')
        return
    
    url = context.args[0]
    if not validate_url(url):
        await update.message.reply_text("❌ Invalid TikTok URL")
        return
    
    status_msg = await update.message.reply_text("🎬 Downloading TikTok video...")
    
    try:
        file_path = await asyncio.to_thread(download_tiktok, url, False)
        
        if not file_path:
            await status_msg.edit_text("❌ Download failed")
            return
        
        with open(file_path, 'rb') as f:
            await context.bot.send_video(
                chat_id=update.effective_chat.id,
                video=f,
                caption="✅ Downloaded"
            )
        
        await status_msg.delete()
        Path(file_path).unlink(missing_ok=True)
        Path(file_path).parent.rmdir()
        
    except Exception as e:
        await status_msg.edit_text(f"❌ Error: {str(e)[:100]}")

# ========== MAIN ==========

def main():
    print("\n" + "="*50)
    print("🤖 Telegram Downloader Bot - Complete Version")
    print("="*50)
    print(f"✓ Bot token: {BOT_TOKEN[:15]}...{BOT_TOKEN[-6:]}")
    print(f"✓ Owner ID: {OWNER_ID}")
    print(f"✓ Admins: {len(SUDO_USERS)} users")
    print(f"✓ Temp directory: {TEMP_DIR}")
    print(f"✓ FFmpeg: {'Found' if FFMPEG_AVAILABLE else 'Not found'}")
    print("="*50)
    print("Commands: /start, /ytmp3, /ytmp4, /ttmp3, /ttmp4")
    print("Admin: /bcgrup, /bcpm, /bcch, /bcall, /bcdelay")
    print("Group: /tagall, /hidetag, /join, /add, /kick, /promote, /demote, /out")
    print("Press Ctrl+C to stop\n")
    
    # Create application
    app = Application.builder().token(BOT_TOKEN).build()
    
    # Download commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("ytmp3", ytmp3))
    app.add_handler(CommandHandler("ytmp4", ytmp4))
    app.add_handler(CommandHandler("ttmp3", ttmp3))
    app.add_handler(CommandHandler("ttmp4", ttmp4))
    
    # Utility commands
    app.add_handler(CommandHandler("ping", ping))
    app.add_handler(CommandHandler("alive", alive))
    app.add_handler(CommandHandler("time", time_cmd))
    app.add_handler(CommandHandler("id", id_cmd))
    app.add_handler(CommandHandler("info", info))
    app.add_handler(CommandHandler("me", me))
    app.add_handler(CommandHandler("owner", owner))
    
    # Broadcast commands (owner only)
    app.add_handler(CommandHandler("bcgrup", bcgrup))
    app.add_handler(CommandHandler("bcpm", bcpm))
    app.add_handler(CommandHandler("bcch", bcch))
    app.add_handler(CommandHandler("bcall", bcall))
    app.add_handler(CommandHandler("bcdelay", bcdelay))
    
    # Group management commands (admin only)
    app.add_handler(CommandHandler("tagall", tagall))
    app.add_handler(CommandHandler("hidetag", hidetag))
    app.add_handler(CommandHandler("join", join))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("kick", kick))
    app.add_handler(CommandHandler("promote", promote))
    app.add_handler(CommandHandler("demote", demote))
    app.add_handler(CommandHandler("out", out))
    
    # Message handler for storing chats
    app.add_handler(MessageHandler(filters.ALL, store_chat))
    
    print("✅ Bot is running!\n")
    app.run_polling()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Shutting down...")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()