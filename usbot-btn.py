#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
TELEGRAM DOWNLOADER BOT - FIXED VERSION
Author: HanzTenzu!!
Version: 4.1.0 FIXED
"""

import os
import sys
import time
import asyncio
import shutil
import json
import re
from pathlib import Path
from datetime import datetime
from typing import Optional, List

SCRIPT_DIR = Path(__file__).parent.absolute()
TEMP_DIR = SCRIPT_DIR / "downloads_temp"
TEMP_DIR.mkdir(parents=True, exist_ok=True)

BOT_TOKEN = "8637402724:AAHxwG0UkYAyADEsbWwf8Ii7l4Km7XbmUQM"
OWNER_ID = 8663973029  # Ganti dengan ID kamu
SUDO_USERS = {0}  # Tambah ID admin lain

DEFAULT_BROADCAST_DELAY_MS = 1000
MAX_BROADCAST_DELAY_MS = 30000
MIN_BROADCAST_DELAY_MS = 100
MAX_FILE_SIZE_MB = 49

try:
    from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
    from telegram.ext import (
        Application, CommandHandler, CallbackQueryHandler,
        MessageHandler, filters, ContextTypes
    )
    from telegram.constants import ChatAction, ChatType
except ImportError:
    print("Install: pip install python-telegram-bot==20.7")
    sys.exit(1)

try:
    import yt_dlp
except ImportError:
    print("Install: pip install yt-dlp")
    sys.exit(1)

FFMPEG_AVAILABLE = shutil.which('ffmpeg') is not None

# ========== HELPERS ==========
def is_admin(user_id: int) -> bool:
    return user_id in SUDO_USERS or user_id == OWNER_ID

def is_owner(user_id: int) -> bool:
    return user_id == OWNER_ID

def validate_url(url: str) -> bool:
    allowed = ("youtube.com", "youtu.be", "tiktok.com", "vt.tiktok.com")
    return any(domain in url for domain in allowed)

def parse_delay(delay_str: str) -> int:
    try:
        if delay_str.endswith('s'):
            return int(float(delay_str[:-1]) * 1000)
        elif delay_str.endswith('m'):
            return int(float(delay_str[:-1]) * 60000)
        else:
            return int(float(delay_str))
    except:
        return DEFAULT_BROADCAST_DELAY_MS

# ========== MENUS (Elegant Style) ==========
def get_main_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("YouTube", callback_data="menu_youtube"),
            InlineKeyboardButton("TikTok", callback_data="menu_tiktok"),
        ],
        [
            InlineKeyboardButton("Utility", callback_data="menu_utility"),
            InlineKeyboardButton("Group", callback_data="menu_group"),
        ],
        [
            InlineKeyboardButton("Admin Menu", callback_data="menu_admin"),
        ],
        [
            InlineKeyboardButton("Info", callback_data="menu_info"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_youtube_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Audio  MP3", callback_data="yt_audio"),
            InlineKeyboardButton("Video  MP4", callback_data="yt_video"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_tiktok_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Audio  MP3", callback_data="tt_audio"),
            InlineKeyboardButton("Video  MP4", callback_data="tt_video"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_utility_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Speed", callback_data="util_ping"),
            InlineKeyboardButton("Alive", callback_data="util_alive"),
            InlineKeyboardButton("Time", callback_data="util_time"),
        ],
        [
            InlineKeyboardButton("My ID", callback_data="util_id"),
            InlineKeyboardButton("Profile", callback_data="util_me"),
            InlineKeyboardButton("Stats", callback_data="util_stats"),
        ],
        [
            InlineKeyboardButton("Bot Info", callback_data="util_info"),
            InlineKeyboardButton("Owner", callback_data="util_owner"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_admin_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Broadcast Grup", callback_data="admin_bcgrup"),
            InlineKeyboardButton("Broadcast Private", callback_data="admin_bcpm"),
        ],
        [
            InlineKeyboardButton("Broadcast Channel", callback_data="admin_bcch"),
            InlineKeyboardButton("Broadcast Semua", callback_data="admin_bcall"),
        ],
        [
            InlineKeyboardButton("Set Delay", callback_data="admin_bcdelay"),
            InlineKeyboardButton("Broadcast Stats", callback_data="admin_bcstats"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_group_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Tag All", callback_data="group_tagall"),
            InlineKeyboardButton("Hide Tag", callback_data="group_hidetag"),
        ],
        [
            InlineKeyboardButton("Join Chat", callback_data="group_join"),
            InlineKeyboardButton("Add User", callback_data="group_add"),
        ],
        [
            InlineKeyboardButton("Kick", callback_data="group_kick"),
            InlineKeyboardButton("Promote", callback_data="group_promote"),
            InlineKeyboardButton("Demote", callback_data="group_demote"),
        ],
        [
            InlineKeyboardButton("Leave Grup", callback_data="group_out"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_info_menu() -> InlineKeyboardMarkup:
    keyboard = [
        [
            InlineKeyboardButton("Bot Info", callback_data="util_info"),
            InlineKeyboardButton("Commands", callback_data="info_commands"),
        ],
        [
            InlineKeyboardButton("Stats", callback_data="util_stats"),
            InlineKeyboardButton("Owner", callback_data="util_owner"),
        ],
        [
            InlineKeyboardButton("Kembali", callback_data="main_menu"),
            InlineKeyboardButton("Tutup", callback_data="close_menu"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_back_menu(back_callback: str) -> InlineKeyboardMarkup:
    keyboard = [[
        InlineKeyboardButton("Kembali", callback_data=back_callback),
        InlineKeyboardButton("Tutup", callback_data="close_menu"),
    ]]
    return InlineKeyboardMarkup(keyboard)

# ========== BROADCAST MANAGER ==========
class BroadcastManager:
    def __init__(self):
        self.current_delay = DEFAULT_BROADCAST_DELAY_MS

    def set_delay(self, delay_ms: int) -> int:
        self.current_delay = max(MIN_BROADCAST_DELAY_MS, min(delay_ms, MAX_BROADCAST_DELAY_MS))
        return self.current_delay

    async def send_broadcast(self, context: ContextTypes.DEFAULT_TYPE, chat_ids: List[int], message: str) -> tuple:
        success, failed = 0, 0
        for i, chat_id in enumerate(chat_ids):
            try:
                await context.bot.send_message(chat_id=chat_id, text=message)
                success += 1
                if i < len(chat_ids) - 1:
                    await asyncio.sleep(self.current_delay / 1000)
            except:
                failed += 1
        return success, failed

    async def get_stored_chats(self, chat_type: str) -> List[int]:
        files = {
            'groups': SCRIPT_DIR / "groups.json",
            'private': SCRIPT_DIR / "private_chats.json",
            'channels': SCRIPT_DIR / "channels.json",
        }
        file_path = files.get(chat_type)
        if file_path and file_path.exists():
            try:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                key = chat_type
                if key in data:
                    # FIX Bug #5: selalu return list of int
                    return [c['id'] if isinstance(c, dict) else c for c in data[key]]
            except:
                pass
        return []

broadcast_manager = BroadcastManager()

# ========== CHAT STORAGE ==========
async def store_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if not chat:
        return
    chat_data = {
        'id': chat.id,
        'type': chat.type,
        'title': chat.title or getattr(chat, 'first_name', '') or '',
        'username': chat.username or '',
    }
    if chat.type in [ChatType.GROUP, ChatType.SUPERGROUP]:
        file_path, key = SCRIPT_DIR / "groups.json", 'groups'
    elif chat.type == ChatType.PRIVATE:
        file_path, key = SCRIPT_DIR / "private_chats.json", 'private'
    elif chat.type == ChatType.CHANNEL:
        file_path, key = SCRIPT_DIR / "channels.json", 'channels'
    else:
        return

    data = {}
    if file_path.exists():
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
        except:
            pass

    if key not in data:
        data[key] = []

    existing_ids = [c['id'] if isinstance(c, dict) else c for c in data[key]]
    if chat.id not in existing_ids:
        data[key].append(chat_data)
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)

# ========== DOWNLOAD FUNCTIONS ==========
def download_youtube(url: str, is_audio: bool = False) -> Optional[str]:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    temp_dir = TEMP_DIR / f"yt_{timestamp}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        if is_audio:
            opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}],
                'outtmpl': str(temp_dir / "%(title)s.%(ext)s"),
                'quiet': True, 'no_warnings': True, 'restrictfilenames': True,
            }
        else:
            opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': str(temp_dir / "%(title)s.%(ext)s"),
                'quiet': True, 'no_warnings': True, 'restrictfilenames': True,
            }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
            files = list(temp_dir.glob("*"))
            for f in files:
                if f.suffix in ['.mp3', '.mp4', '.webm', '.m4a']:
                    return str(f)
    except Exception as e:
        print(f"YouTube error: {e}")
    return None

def download_tiktok(url: str, is_audio: bool = False) -> Optional[str]:
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    temp_dir = TEMP_DIR / f"tt_{timestamp}"
    temp_dir.mkdir(parents=True, exist_ok=True)
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        if is_audio:
            opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{'key': 'FFmpegExtractAudio', 'preferredcodec': 'mp3', 'preferredquality': '192'}],
                'outtmpl': str(temp_dir / "%(title)s.%(ext)s"),
                'quiet': True, 'no_warnings': True, 'restrictfilenames': True, 'headers': headers,
            }
        else:
            opts = {
                'format': 'best[ext=mp4]/best',
                'outtmpl': str(temp_dir / "%(title)s.%(ext)s"),
                'quiet': True, 'no_warnings': True, 'restrictfilenames': True, 'headers': headers,
            }
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])
            files = list(temp_dir.glob("*"))
            if files:
                return str(files[0])
    except Exception as e:
        print(f"TikTok error: {e}")
    return None

# ========== UNIFIED MESSAGE HANDLER (FIX Bug #1) ==========
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Satu handler untuk semua teks — cek state secara berurutan."""
    await store_chat(update, context)
    text = update.message.text.strip()
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    # --- Delay setter ---
    if context.user_data.get('waiting_for_delay'):
        if not is_admin(user_id):
            return
        new_delay = broadcast_manager.set_delay(parse_delay(text))
        await update.message.reply_text(f"Delay diset ke {new_delay}ms")
        del context.user_data['waiting_for_delay']
        return

    # --- Broadcast ---
    if context.user_data.get('waiting_for_broadcast'):
        if not is_admin(user_id):
            return
        bc_type = context.user_data['waiting_for_broadcast']
        if bc_type == 'all':
            groups   = await broadcast_manager.get_stored_chats('groups')
            private  = await broadcast_manager.get_stored_chats('private')
            channels = await broadcast_manager.get_stored_chats('channels')
            chats = groups + private + channels
        else:
            chats = await broadcast_manager.get_stored_chats(bc_type)

        if not chats:
            await update.message.reply_text(f"Tidak ada {bc_type} tersimpan.")
            del context.user_data['waiting_for_broadcast']
            return

        status = await update.message.reply_text(f"Broadcasting ke {len(chats)} chat...")
        s, f = await broadcast_manager.send_broadcast(context, chats, text)
        await status.edit_text(f"Selesai!\nTerkirim: {s}  |  Gagal: {f}")
        del context.user_data['waiting_for_broadcast']
        return

    # --- Group actions ---
    for key in ['waiting_for_join', 'waiting_for_add', 'waiting_for_kick',
                'waiting_for_promote', 'waiting_for_demote', 'waiting_for_hidetag']:
        if context.user_data.get(key):
            await _handle_group_action(update, context, key, text, chat_id)
            return

    # --- URL download ---
    if context.user_data.get('waiting_for_url'):
        await _do_download(update, context, text, chat_id)
        return

    # --- Auto-detect URL ---
    if validate_url(text):
        # Default: detect platform
        if 'youtube.com' in text or 'youtu.be' in text:
            await update.message.reply_text(
                "YouTube URL terdeteksi. Pilih format:",
                reply_markup=get_youtube_menu()
            )
            # simpan URL untuk dipakai setelah tombol ditekan
            context.user_data['pending_url'] = text
        elif 'tiktok.com' in text:
            await update.message.reply_text(
                "TikTok URL terdeteksi. Pilih format:",
                reply_markup=get_tiktok_menu()
            )
            context.user_data['pending_url'] = text

async def _handle_group_action(update, context, key, text, chat_id):
    if key == 'waiting_for_join':
        try:
            await context.bot.approve_chat_join_request(chat_id=text, user_id=update.effective_user.id)
            await update.message.reply_text("Berhasil join!")
        except Exception as e:
            await update.message.reply_text(f"Gagal join: {str(e)[:100]}\nPastikan link valid.")
        del context.user_data['waiting_for_join']

    elif key == 'waiting_for_add':
        username = text.replace('@', '')
        try:
            user = await context.bot.get_chat(f"@{username}")
            await context.bot.add_chat_members(chat_id=chat_id, user_ids=[user.id])
            await update.message.reply_text(f"@{username} berhasil ditambahkan.")
        except Exception as e:
            await update.message.reply_text(f"Gagal: {str(e)[:100]}")
        del context.user_data['waiting_for_add']

    elif key == 'waiting_for_kick':
        username = text.replace('@', '')
        try:
            user = await context.bot.get_chat(f"@{username}")
            await context.bot.ban_chat_member(chat_id=chat_id, user_id=user.id)
            await context.bot.unban_chat_member(chat_id=chat_id, user_id=user.id)
            await update.message.reply_text(f"@{username} telah dikick.")
        except Exception as e:
            await update.message.reply_text(f"Gagal: {str(e)[:100]}")
        del context.user_data['waiting_for_kick']

    elif key == 'waiting_for_promote':
        username = text.replace('@', '')
        try:
            user = await context.bot.get_chat(f"@{username}")
            await context.bot.promote_chat_member(
                chat_id=chat_id, user_id=user.id,
                can_change_info=True, can_post_messages=True, can_edit_messages=True,
                can_delete_messages=True, can_invite_users=True,
                can_restrict_members=True, can_pin_messages=True, can_promote_members=False
            )
            await update.message.reply_text(f"@{username} dipromote.")
        except Exception as e:
            await update.message.reply_text(f"Gagal: {str(e)[:100]}")
        del context.user_data['waiting_for_promote']

    elif key == 'waiting_for_demote':
        username = text.replace('@', '')
        try:
            user = await context.bot.get_chat(f"@{username}")
            await context.bot.promote_chat_member(
                chat_id=chat_id, user_id=user.id,
                can_change_info=False, can_post_messages=False, can_edit_messages=False,
                can_delete_messages=False, can_invite_users=False,
                can_restrict_members=False, can_pin_messages=False, can_promote_members=False
            )
            await update.message.reply_text(f"@{username} didemote.")
        except Exception as e:
            await update.message.reply_text(f"Gagal: {str(e)[:100]}")
        del context.user_data['waiting_for_demote']

    elif key == 'waiting_for_hidetag':
        try:
            admins = await context.bot.get_chat_administrators(chat_id)
            mentions = " ".join([f"@{a.user.username}" for a in admins if a.user.username])
            await update.message.reply_text(f"*Admin Notice*\n\n{text}\n\n{mentions}", parse_mode='Markdown')
        except:
            await update.message.reply_text(f"*Admin Notice*\n\n{text}", parse_mode='Markdown')
        del context.user_data['waiting_for_hidetag']

async def _do_download(update: Update, context: ContextTypes.DEFAULT_TYPE, url: str, chat_id: int):
    """FIX Bug #2: download dengan URL yang benar."""
    url_type = context.user_data.get('waiting_for_url')

    if not validate_url(url):
        await update.message.reply_text("URL tidak valid. Kirim link YouTube atau TikTok.")
        return

    status = await update.message.reply_text("Downloading...")
    path = None
    try:
        if url_type == 'yt_audio':
            path = await asyncio.to_thread(download_youtube, url, True)
            media = 'audio'
        elif url_type == 'yt_video':
            path = await asyncio.to_thread(download_youtube, url, False)
            media = 'video'
        elif url_type == 'tt_audio':
            path = await asyncio.to_thread(download_tiktok, url, True)
            media = 'audio'
        else:
            path = await asyncio.to_thread(download_tiktok, url, False)
            media = 'video'

        if not path:
            await status.edit_text("Download gagal. Coba link lain.")
            return

        file_size = Path(path).stat().st_size / (1024 * 1024)
        if file_size > MAX_FILE_SIZE_MB:
            await status.edit_text(f"File terlalu besar ({file_size:.1f}MB). Maks {MAX_FILE_SIZE_MB}MB.")
            return

        await status.edit_text("📤 Uploading...")
        with open(path, 'rb') as f:
            if media == 'audio':
                await context.bot.send_audio(chat_id=chat_id, audio=f, caption="Done — HanzTenzu!!")
            else:
                await context.bot.send_video(chat_id=chat_id, video=f, caption="Done — HanzTenzu!!")
        await status.delete()

    except Exception as e:
        await status.edit_text(f"Error: {str(e)[:100]}")
    finally:
        context.user_data.pop('waiting_for_url', None)
        # FIX Bug #6: pakai shutil.rmtree
        if path:
            try:
                shutil.rmtree(Path(path).parent, ignore_errors=True)
            except:
                pass

# ========== CALLBACK HANDLER ==========
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data
    user_id = update.effective_user.id

    # Navigation
    if data == "main_menu":
        await query.edit_message_text("*Main Menu* — pilih kategori:", reply_markup=get_main_menu(), parse_mode='Markdown')
    elif data == "menu_youtube":
        await query.edit_message_text("*YouTube Downloader*\nPilih format:", reply_markup=get_youtube_menu(), parse_mode='Markdown')
    elif data == "menu_tiktok":
        await query.edit_message_text("*TikTok Downloader*\nPilih format:", reply_markup=get_tiktok_menu(), parse_mode='Markdown')
    elif data == "menu_utility":
        await query.edit_message_text("*Utility*", reply_markup=get_utility_menu(), parse_mode='Markdown')
    elif data == "menu_group":
        await query.edit_message_text("*Group Management*", reply_markup=get_group_menu(), parse_mode='Markdown')
    elif data == "menu_info":
        await query.edit_message_text("*Informasi*", reply_markup=get_info_menu(), parse_mode='Markdown')
    elif data == "menu_admin":
        if not is_admin(user_id):
            await query.answer("Admin only.", show_alert=True)
            return
        await query.edit_message_text("*Admin Panel*", reply_markup=get_admin_menu(), parse_mode='Markdown')
    elif data == "close_menu":
        await query.delete_message()

    # Download — cek apakah ada pending_url dari auto-detect
    elif data in ["yt_audio", "yt_video", "tt_audio", "tt_video"]:
        context.user_data['waiting_for_url'] = data
        pending = context.user_data.pop('pending_url', None)
        if pending:
            # Langsung proses URL yang sudah dikirim sebelumnya
            await query.edit_message_text("Memproses URL...")
            await _do_download(query, context, pending, update.effective_chat.id)
        else:
            platform = "YouTube" if "yt" in data else "TikTok"
            fmt = "MP3" if "audio" in data else "MP4"
            await query.edit_message_text(
                f"Kirim URL {platform} untuk dikonversi ke {fmt}:",
                reply_markup=get_back_menu("menu_youtube" if "yt" in data else "menu_tiktok"),
                parse_mode='Markdown'
            )

# Utility
    elif data == "util_ping":
        start = time.time()
        await query.edit_message_text(f"Pong! `{(time.time()-start)*1000:.0f}ms`", parse_mode='Markdown')
    elif data == "util_alive":
        await query.edit_message_text(f"Bot aktif!\n`{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`", parse_mode='Markdown')
    elif data == "util_time":
        await query.edit_message_text(f"🕐 `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` (UTC+8)", parse_mode='Markdown')
    elif data == "util_id":
        user = update.effective_user
        await query.edit_message_text(f"User ID: `{user.id}`\nChat ID: `{update.effective_chat.id}`", parse_mode='Markdown')
    elif data == "util_info":
        bot_user = await context.bot.get_me()
        await query.edit_message_text(
            f"*{bot_user.first_name}*\n"
            f"ID: `{bot_user.id}`\n"
            f"Owner: `{OWNER_ID}`\n"
            f"FFmpeg: {'✅' if FFMPEG_AVAILABLE else '❌'}\n"
            f"\n*Tenzu The Revols Bot*", parse_mode='Markdown'
        )
    elif data == "util_me":
        user = update.effective_user
        await query.edit_message_text(f"*{user.first_name}*\nID: `{user.id}`\nAdmin: {'✅' if is_admin(user.id) else '❌'}", parse_mode='Markdown')
    elif data == "util_owner":
        await query.edit_message_text(
            f"*Owner Info*\n"
            f"Nama Owner: HanzTenzu!!\n"
            f"Owner ID: `{OWNER_ID}`\n"
            f"Channel: https://t.me/tenzuxrevols\n"
            f"Owner: https://t.me/HanzHardV1\n"
            f"github: https://github.com/elllmarley017-pixel/\n"
            f"TikTok: https://tiktok.com/@despisexxc\n"
            f"Youtube: https://youtube.com/@HanzHardV1",
            parse_mode='Markdown'
        )
    elif data == "util_stats":
        g = await broadcast_manager.get_stored_chats('groups')
        p = await broadcast_manager.get_stored_chats('private')
        c = await broadcast_manager.get_stored_chats('channels')
        await query.edit_message_text(f"*Statistik*\nGrup: {len(g)}\nPrivate: {len(p)}\nChannel: {len(c)}\nDelay: {broadcast_manager.current_delay}ms", parse_mode='Markdown')
    elif data == "info_commands":
        await query.edit_message_text(
            "*Commands*\n"
            "/start — Buka menu\n/menu — Main menu\n/cancel — Batalkan\n"
            "/ytmp3 <url> — YouTube MP3\n/ytmp4 <url> — YouTube MP4\n"
            "/ttmp3 <url> — TikTok MP3\n/ttmp4 <url> — TikTok MP4\n"
            "/ping /alive /id /info /me /stats\n\n"
            "*Tenzu The Revols Bot*",
            parse_mode='Markdown'
        )
        
    # Broadcast (admin only)
    elif data in ["admin_bcgrup", "admin_bcpm", "admin_bcch", "admin_bcall"]:
        if not is_admin(user_id):
            await query.answer("Admin only.", show_alert=True)
            return
        bc_type = {'admin_bcgrup': 'groups', 'admin_bcpm': 'private',
                   'admin_bcch': 'channels', 'admin_bcall': 'all'}[data]
        context.user_data['waiting_for_broadcast'] = bc_type
        await query.edit_message_text(f"Kirim pesan untuk broadcast ke *{bc_type}*:", reply_markup=get_back_menu("menu_admin"), parse_mode='Markdown')
    elif data == "admin_bcdelay":
        if not is_admin(user_id):
            await query.answer("Admin only.", show_alert=True)
            return
        context.user_data['waiting_for_delay'] = True
        await query.edit_message_text(f"⏱ Delay saat ini: `{broadcast_manager.current_delay}ms`\nKirim delay baru (contoh: `500`, `2s`, `1m`):", reply_markup=get_back_menu("menu_admin"), parse_mode='Markdown')
    elif data == "admin_bcstats":
        g = await broadcast_manager.get_stored_chats('groups')
        p = await broadcast_manager.get_stored_chats('private')
        c = await broadcast_manager.get_stored_chats('channels')
        await query.edit_message_text(f"*Broadcast Stats*\nGrup: {len(g)}\nPrivate: {len(p)}\nChannel: {len(c)}\nDelay: {broadcast_manager.current_delay}ms", parse_mode='Markdown')

    # Group management
    elif data == "group_tagall":
        if update.effective_chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
            await query.answer("Hanya untuk grup!", show_alert=True)
            return
        await tagall_cmd(update, context)  # FIX Bug #3
    elif data == "group_hidetag":
        context.user_data['waiting_for_hidetag'] = True
        await query.edit_message_text("Kirim pesan rahasia (hanya admin yang ditag):", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_join":
        context.user_data['waiting_for_join'] = True
        await query.edit_message_text("➕ Kirim link invite:\n`https://t.me/joinchat/xxxxx`", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_add":
        context.user_data['waiting_for_add'] = True
        await query.edit_message_text("Kirim username: `@username`", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_kick":
        context.user_data['waiting_for_kick'] = True
        await query.edit_message_text("🔨 Kirim username yang akan dikick: `@username`", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_promote":
        context.user_data['waiting_for_promote'] = True
        await query.edit_message_text("⬆ Kirim username yang akan dipromote: `@username`", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_demote":
        context.user_data['waiting_for_demote'] = True
        await query.edit_message_text("⬇ Kirim username yang akan didemote: `@username`", reply_markup=get_back_menu("menu_group"), parse_mode='Markdown')
    elif data == "group_out":
        await query.edit_message_text("Keluar dari grup...")
        await out_cmd(update, context)  # FIX Bug #4

# ========== COMMAND HANDLERS ==========
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await store_chat(update, context)
    await update.message.reply_text(
        "Selamat datang!\nSaya @hnzxtz_aibot Yang dibuat oleh @HanzHardV1\nbuka menu:",
        reply_markup=get_main_menu(), 
        parse_mode='HTML'
    )

async def menu_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("*Main Menu*", reply_markup=get_main_menu(), parse_mode='Markdown')

async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("Semua operasi dibatalkan.", reply_markup=get_main_menu())

# FIX Bug #2: command download langsung baca URL dari args
async def ytmp3_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Penggunaan: `/ytmp3 <url>`", parse_mode='Markdown')
        return
    url = context.args[0]
    context.user_data['waiting_for_url'] = 'yt_audio'
    await _do_download(update, context, url, update.effective_chat.id)

async def ytmp4_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Penggunaan: `/ytmp4 <url>`", parse_mode='Markdown')
        return
    url = context.args[0]
    context.user_data['waiting_for_url'] = 'yt_video'
    await _do_download(update, context, url, update.effective_chat.id)

async def ttmp3_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Penggunaan: `/ttmp3 <url>`", parse_mode='Markdown')
        return
    url = context.args[0]
    context.user_data['waiting_for_url'] = 'tt_audio'
    await _do_download(update, context, url, update.effective_chat.id)

async def ttmp4_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Penggunaan: `/ttmp4 <url>`", parse_mode='Markdown')
        return
    url = context.args[0]
    context.user_data['waiting_for_url'] = 'tt_video'
    await _do_download(update, context, url, update.effective_chat.id)

async def ping_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    start = time.time()
    msg = await update.message.reply_text("Pong!")
    await msg.edit_text(f"Pong! `{(time.time()-start)*1000:.0f}ms`", parse_mode='Markdown')

async def alive_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Bot aktif!\n`{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`", parse_mode='Markdown')

async def time_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"🕐 `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` (UTC+8)", parse_mode='Markdown')

async def id_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"User ID: `{update.effective_user.id}`\nChat ID: `{update.effective_chat.id}`", parse_mode='Markdown')

async def info_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    bot = await context.bot.get_me()
    await update.message.reply_text(f"*{bot.first_name}*\nID: `{bot.id}`\nOwner: `{OWNER_ID}`\nFFmpeg: {'✅' if FFMPEG_AVAILABLE else '❌'}", parse_mode='Markdown')

async def me_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    await update.message.reply_text(f"*{u.first_name}*\nID: `{u.id}`\nAdmin: {'✅' if is_admin(u.id) else '❌'}", parse_mode='Markdown')

async def owner_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"Owner ID: `{OWNER_ID}`", parse_mode='Markdown')

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    g = await broadcast_manager.get_stored_chats('groups')
    p = await broadcast_manager.get_stored_chats('private')
    c = await broadcast_manager.get_stored_chats('channels')
    await update.message.reply_text(f"*Statistik*\nGrup: {len(g)}\nPrivate: {len(p)}\nChannel: {len(c)}\nDelay: {broadcast_manager.current_delay}ms", parse_mode='Markdown')

async def tagall_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    if chat.type not in [ChatType.GROUP, ChatType.SUPERGROUP]:
        if update.message:
            await update.message.reply_text("Hanya untuk grup!")
        return
    try:
        admins = await chat.get_administrators()
        mentions = " ".join([f"@{a.user.username}" for a in admins if a.user.username])
        text = f"Perhatian!\n{mentions}"
        if update.message:
            await update.message.reply_text(text)
        elif update.callback_query:
            await update.callback_query.message.reply_text(text)
    except Exception as e:
        if update.message:
            await update.message.reply_text(f"Error: {str(e)[:100]}")

async def out_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if update.message:
        await update.message.reply_text("Sampai jumpa!")
    await context.bot.leave_chat(chat_id=chat_id)

# Broadcast commands
async def _bc_cmd(update, context, chat_type: str):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("Owner only.")
        return
    if not context.args:
        await update.message.reply_text(f"/bc{chat_type} [delay] <pesan>")
        return
    start_idx = 0
    if context.args[0].replace('.', '').isdigit() or context.args[0].endswith(('s', 'm')):
        broadcast_manager.set_delay(parse_delay(context.args[0]))
        start_idx = 1
    if start_idx >= len(context.args):
        await update.message.reply_text("Pesan tidak boleh kosong.")
        return
    msg = ' '.join(context.args[start_idx:])

    if chat_type == 'all':
        g = await broadcast_manager.get_stored_chats('groups')
        p = await broadcast_manager.get_stored_chats('private')
        c = await broadcast_manager.get_stored_chats('channels')
        chats = g + p + c
    else:
        type_map = {'grup': 'groups', 'pm': 'private', 'ch': 'channels'}
        chats = await broadcast_manager.get_stored_chats(type_map.get(chat_type, chat_type))

    if not chats:
        await update.message.reply_text("Tidak ada chat tersimpan.")
        return
    status = await update.message.reply_text(f"Broadcasting ke {len(chats)} chat...")
    s, f = await broadcast_manager.send_broadcast(context, chats, msg)
    await status.edit_text(f"Selesai!\nTerkirim: {s}  |  Gagal: {f}\nDelay: {broadcast_manager.current_delay}ms")

async def bcgrup_cmd(update, context): await _bc_cmd(update, context, 'grup')
async def bcpm_cmd(update, context):   await _bc_cmd(update, context, 'pm')
async def bcch_cmd(update, context):   await _bc_cmd(update, context, 'ch')
async def bcall_cmd(update, context):  await _bc_cmd(update, context, 'all')

async def bcdelay_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_owner(update.effective_user.id):
        await update.message.reply_text("Owner only.")
        return
    if not context.args:
        await update.message.reply_text(f"Delay saat ini: `{broadcast_manager.current_delay}ms`\n/bcdelay <ms|s|m>", parse_mode='Markdown')
        return
    new_delay = broadcast_manager.set_delay(parse_delay(context.args[0]))
    await update.message.reply_text(f"Delay diset ke `{new_delay}ms`", parse_mode='Markdown')

async def bcstats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await stats_cmd(update, context)

# ========== MAIN ==========
def main():
    print("\n" + "="*55)
    print("TELEGRAM BOT — HanzTenzu!! v4.1 FIXED")
    print("="*55)
    print(f"  Token  : {BOT_TOKEN[:15]}...{BOT_TOKEN[-6:]}")
    print(f"  Owner  : {OWNER_ID}")
    print(f"  FFmpeg : {'✅' if FFMPEG_AVAILABLE else '❌ (audio convert mungkin gagal)'}")
    print(f"  TempDir: {TEMP_DIR}")
    print("="*55 + "\n")

    app = Application.builder().token(BOT_TOKEN).build()

    # Commands
    app.add_handler(CommandHandler("start",   start_cmd))
    app.add_handler(CommandHandler("menu",    menu_cmd))
    app.add_handler(CommandHandler("cancel",  cancel_cmd))
    app.add_handler(CommandHandler("ytmp3",   ytmp3_cmd))
    app.add_handler(CommandHandler("ytmp4",   ytmp4_cmd))
    app.add_handler(CommandHandler("ttmp3",   ttmp3_cmd))
    app.add_handler(CommandHandler("ttmp4",   ttmp4_cmd))
    app.add_handler(CommandHandler("ping",    ping_cmd))
    app.add_handler(CommandHandler("alive",   alive_cmd))
    app.add_handler(CommandHandler("time",    time_cmd))
    app.add_handler(CommandHandler("id",      id_cmd))
    app.add_handler(CommandHandler("info",    info_cmd))
    app.add_handler(CommandHandler("me",      me_cmd))
    app.add_handler(CommandHandler("owner",   owner_cmd))
    app.add_handler(CommandHandler("stats",   stats_cmd))
    app.add_handler(CommandHandler("tagall",  tagall_cmd))
    app.add_handler(CommandHandler("out",     out_cmd))
    app.add_handler(CommandHandler("bcgrup",  bcgrup_cmd))
    app.add_handler(CommandHandler("bcpm",    bcpm_cmd))
    app.add_handler(CommandHandler("bcch",    bcch_cmd))
    app.add_handler(CommandHandler("bcall",   bcall_cmd))
    app.add_handler(CommandHandler("bcdelay", bcdelay_cmd))
    app.add_handler(CommandHandler("bcstats", bcstats_cmd))

    # Callbacks & Messages
    app.add_handler(CallbackQueryHandler(button_handler))
    # FIX Bug #1: SATU handler untuk semua teks
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Bot running! Kirim /start ke bot kamu di Telegram.\n")
    app.run_polling()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n👋 Bot dihentikan.")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()