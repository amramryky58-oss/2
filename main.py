import asyncio
loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)

import os
import sys
import json
import time
import base64
import glob
import random
import re
import string
import subprocess
from datetime import datetime, timedelta
from flask import Flask
from threading import Thread
from telethon import TelegramClient, events
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.photos import UploadProfilePhotoRequest, DeletePhotosRequest
from telethon.tl.functions.users import GetFullUserRequest
from PIL import Image
import requests
import pytz
import qrcode

# ================= السيرفر الوهمي =================
app = Flask('')

@app.route('/')
def home():
    return "Bot is running!"

def run_web():
    app.run(host='0.0.0.0', port=8080, use_reloader=False)

def keep_alive():
    t = Thread(target=run_web, daemon=True)
    t.start()

# ================= الإعدادات =================
class Config:
    API_ID = 35666126
    API_HASH = '733b0c596942078cf22b3e32cea7d819'
    PHONE = '+9647849321201'
    SESSION = '/app/ultimate_bot'

    GROQ_KEY = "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"

    OPENROUTER_KEY = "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"
    WEATHER_KEY = "DBLCACRH2S7VZY5FLYQ2H6BWR"
    PIXABAY_KEY = "57616773-461625cc5d3e09872caa72777"
    PEXELS_KEY = "EZCoYjPGM0qLgjWIIss2TkybAynVyMOLrXR4p8lTSltGQNv02h2KTH0B"
    STABILITY_KEY = "kkX8jug2Y9GvrtoqA62ACc9U9fj62a8thEgfkf6Bqdjrmrxe"

    TEMP = "temp"

# ================= أدوات =================
class U:
    @staticmethod
    def clean():
        os.makedirs(Config.TEMP, exist_ok=True)
        for f in glob.glob(f"{Config.TEMP}/*"):
            try:
                os.remove(f)
            except:
                pass

    @staticmethod
    def rm(path):
        try:
            if os.path.exists(path):
                os.remove(path)
        except:
            pass

clock_active = False

# ================= البوت =================
class Bot:
    def __init__(self):
        self.client = TelegramClient(
            Config.SESSION,
            Config.API_ID,
            Config.API_HASH
        )
        self.my_id = None
        self.start_time = time.time()
        self.ai_mode = False
        self.formats = {
            'bold': False,
            'italic': False,
            'underline': False,
            'strike': False,
            'spoiler': False,
            'mono': False
        }
        self.emojis = {
            'قلب': '❤️', 'ضحك': '😂', 'حب': '😍', 'غضب': '😡', 'خوف': '😱',
            'وردة': '🌹', 'شمس': '☀️', 'قمر': '🌙', 'نجم': '⭐',
            'نار': '🔥', 'ماء': '💧', 'سيارة': '🚗', 'طائرة': '✈️',
            'كرة': '⚽', 'موسيقى': '🎵', 'هاتف': '📱', 'مال': '💰',
            'هدية': '🎁', 'بيتزا': '🍕', 'برجر': '🍔', 'قهوة': '☕'
        }
        self.setup()

    def is_me(self, e):
        return e.sender_id == self.my_id

    # ================= الذكاء الاصطناعي =================
    def ai(self, msg):
        try:
            r_models = requests.get(
                "https://api.groq.com/openai/v1/models",
                headers={"Authorization": f"Bearer {Config.GROQ_KEY}"},
                timeout=15
            )

            if r_models.status_code != 200:
                return f"⚠️ Groq Models Error: {r_models.status_code}"

            models = r_models.json().get("data", [])
            chat_models = []

            for m in models:
                mid = m.get("id", "").lower()
                if any(x in mid for x in ["embed", "whisper", "tts", "moderation", "guard", "classification"]):
                    continue
                if any(x in mid for x in ["llama", "mixtral", "gemma", "qwen", "deepseek", "gpt"]):
                    chat_models.append(m.get("id"))

            priority_order = ["70b", "8b", "instant", "versatile", "mixtral", "qwen"]

            def priority(name):
                low = name.lower()
                for i, p in enumerate(priority_order):
                    if p in low:
                        return i
                return 99

            chat_models.sort(key=priority)

            system_prompt = "أنت مساعد ذكي جداً. أجب على أي سؤال بلغة المستخدم بشكل مفيد وواضح ومختصر. لا ترد بأرقام عشوائية أبداً."

            for model_id in chat_models[:5]:
                try:
                    r = requests.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {Config.GROQ_KEY}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": model_id,
                            "messages": [
                                {"role": "system", "content": system_prompt},
                                {"role": "user", "content": msg}
                            ],
                            "max_tokens": 700,
                            "temperature": 0.7
                        },
                        timeout=25
                    )

                    if r.status_code == 200:
                        content = r.json()["choices"][0]["message"]["content"]
                        if content and not re.fullmatch(r'[\d\.\s]+', content.strip()):
                            return content

                except:
                    continue

            return "⚠️ جميع الموديلات مشغولة حالياً، جرب بعد قليل."

        except Exception as e:
            return f"⚠️ خطأ: {str(e)}"

    # ================= الأوامر =================
    def setup(self):
        c = self.client
        me = self.is_me

        @c.on(events.NewMessage(pattern=r'^\.ساعة$', func=me))
        async def toggle_clock(e):
            global clock_active
            clock_active = not clock_active
            if clock_active:
                await self.update_clock()
                await e.edit("✅ تم تفعيل الساعة")
            else:
                await e.edit("❌ تم إيقاف الساعة")

        @c.on(events.NewMessage(pattern=r'^\.غامق$', func=me))
        async def t_bold(e):
            self.formats['bold'] = not self.formats['bold']
            await e.edit(f"✅ الغامق: {'مفعل' if self.formats['bold'] else 'معطل'}")

        @c.on(events.NewMessage(pattern=r'^\.مائل$', func=me))
        async def t_italic(e):
            self.formats['italic'] = not self.formats['italic']
            await e.edit(f"✅ المائل: {'مفعل' if self.formats['italic'] else 'معطل'}")

        @c.on(events.NewMessage(pattern=r'^\.تسطير$', func=me))
        async def t_underline(e):
            self.formats['underline'] = not self.formats['underline']
            await e.edit(f"✅ التسطير: {'مفعل' if self.formats['underline'] else 'معطل'}")

        @c.on(events.NewMessage(pattern=r'^\.مخفي$', func=me))
        async def t_spoiler(e):
            self.formats['spoiler'] = not self.formats['spoiler']
            await e.edit(f"✅ المخفي: {'مفعل' if self.formats['spoiler'] else 'معطل'}")

        @c.on(events.NewMessage(pattern=r'^\.إيقاف$', func=me))
        async def stop(e):
            for k in self.formats:
                self.formats[k] = False
            await e.edit("🔤 تم إيقاف جميع الخطوط")

        for cmd, emoji in self.emojis.items():
            @c.on(events.NewMessage(pattern=f'^\\.{cmd}$', func=me))
            async def emoji_h(e, em=emoji):
                await e.edit(em)

        @c.on(events.NewMessage(pattern=r'^\.حالة$', func=me))
        async def status(e):
            uptime = time.time() - self.start_time
            h = int(uptime // 3600)
            m = int((uptime % 3600) // 60)
            s = int(uptime % 60)
            await e.edit(f"📊 الحالة:\n🟢 يعمل\n⏱️ {h}س {m}د {s}ث\n🧠 الذكاء: {'مفعل' if self.ai_mode else 'معطل'}")

        @c.on(events.NewMessage(pattern=r'^\.ذكاء$', func=me))
        async def toggle_ai(e):
            self.ai_mode = not self.ai_mode
            await e.edit(f"🧠 الذكاء: {'مفعل' if self.ai_mode else 'معطل'}")

        @c.on(events.NewMessage(func=lambda e: not e.raw_text.startswith('.')))
        async def ai_handler(e):
            if not self.ai_mode or e.sender_id == self.my_id or not e.raw_text:
                return
            try:
                await e.reply(self.ai(e.raw_text))
            except Exception as ex:
                await e.reply(f"❌ {str(ex)}")

        @c.on(events.NewMessage(pattern=r'^\.الاوامر$', func=me))
        async def commands(e):
            await e.edit("💀 الأوامر:\n\n.ساعة\n.غامق\n.مائل\n.تسطير\n.مخفي\n.إيقاف\n.ذكاء\n.حالة\n.الاوامر")

        @c.on(events.NewMessage(func=lambda e: e.sender_id == self.my_id and not e.raw_text.startswith('.')))
        async def format_handler(e):
            text = e.raw_text
            f = text
            if self.formats['bold']:
                f = f"**{f}**"
            if self.formats['italic']:
                f = f"__{f}__"
            if self.formats['underline']:
                f = f"--{f}--"
            if self.formats['strike']:
                f = f"~~{f}~~"
            if self.formats['spoiler']:
                f = f"||{f}||"
            if self.formats['mono']:
                f = f"`{f}`"
            if f != text:
                try:
                    await e.edit(f)
                except:
                    pass

    async def update_clock(self):
        try:
            tz = pytz.timezone('Asia/Baghdad')
            now = datetime.now(tz)
            clock_name = now.strftime("%I:%M").translate(str.maketrans("0123456789", "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗"))
            me_user = await self.client.get_me()
            await self.client(UpdateProfileRequest(first_name=me_user.first_name or '', last_name=clock_name))
        except:
            pass

    # ================= التشغيل =================
    async def run(self):
        U.clean()
        keep_alive()
        print("⏳ جاري الاتصال...")
        await self.client.connect()

        if not await self.client.is_user_authorized():
            print("⏳ إنشاء QR...")
            qr_login = await self.client.qr_login()
            qr = qrcode.QRCode(version=1, box_size=1, border=1)
            qr.add_data(qr_login.url)
            qr.make(fit=True)
            qr.print_ascii(invert=True)
            print(qr_login.url)
            await qr_login.wait()

        me = await self.client.get_me()
        self.my_id = me.id
        print(f"✅ متصل بنجاح: {me.first_name}")
        await self.client.run_until_disconnected()

if __name__ == '__main__':
    bot = Bot()
    loop.run_until_complete(bot.run())
