import discord
from discord.ext import commands
import random
import asyncio
from flask import Flask
from threading import Thread

# --- ระบบ Keep Alive (ให้บอทออนไลน์ 24 ชม.) ---
app = Flask('')
@app.route('/')
def home(): return "GimiSun V.Final Online!"
def run(): app.run(host='0.0.0.0', port=8080)
def keep_alive(): Thread(target=run).start()

TOKEN = 'MTQ3NTEwMDkwMjI5NjY0OTg2Mg.GYbBXX.spXieDoRk9-Z2vizGAg01mProTwc82X_a_syug'
bot = commands.Bot(command_prefix='!', intents=discord.Intents.all())

user_data = {}

# ฟังก์ชันประกาศคะแนน
async def announce_score(ctx, message):
    channel = discord.utils.get(ctx.guild.text_channels, name="🏆-leaderboard")
    if not channel:
        overwrites = {ctx.guild.default_role: discord.PermissionOverwrite(send_messages=False)}
        channel = await ctx.guild.create_text_channel("🏆-leaderboard", overwrites=overwrites)
    await channel.send(message)

@bot.event
async def on_ready():
    print(f'GimiSun V.Final พร้อมลุยแล้วพี่!: {bot.user}')

# --- 1. เป่ายิ้งฉุบ (Battle Royale 2-4 คน ดวลจนกว่าจะชนะคนเดียว) ---
@bot.command()
async def rps(ctx, *opponents: discord.Member):
    num_players = len(opponents) + 1
    if num_players < 2 or num_players > 4:
        return await ctx.send("❌ ต้องเลือกคนดวล 2-4 คนเท่านั้นนะพี่!")

    players = [ctx.author] + list(opponents)
    guild = ctx.guild
    rooms = {}

    for p in players:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            p: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        rooms[p.id] = await guild.create_text_channel(f"🔒-rps-{p.name}", overwrites=overwrites)

    await ctx.send(f"⚔️ **ศึกดวล {num_players} คนเริ่มแล้ว!** แยกย้ายไปห้องลับของตัวเองเลย!")

    winner_id = None
    while not winner_id:
        choices = {p.id: None for p in players}
        for p_id, room in rooms.items():
            await room.send("👊 พิมพ์อาวุธ: `ค้อน`, `กรรไกร` หรือ `กระดาษ` (ห้ามพิมพ์ผิด!)")

        def check(m):
            return m.author.id in choices and m.content in ['ค้อน', 'กรรไกร', 'กระดาษ'] and m.channel.id in [r.id for r in rooms.values()]

        try:
            for _ in range(len(players)):
                msg = await bot.wait_for('message', check=check, timeout=60.0)
                choices[msg.author.id] = msg.content
                await msg.channel.send("✅ บันทึกแล้ว รอคนอื่นแป๊บ...")

            unique_choices = set(choices.values())
            # กรณีเสมอ
            if len(unique_choices) == 1 or len(unique_choices) == 3:
                for room in rooms.values(): await room.send("♻️ **เสมอว่ะ!** ทุกคนต้องเลือกใหม่ ห้องจะไม่ลบจนกว่าจะมีคนชนะ!")
                continue

            # กรณีมีคนชนะ/แพ้
            v = list(unique_choices)
            win_map = {"ค้อน": "กรรไกร", "กรรไกร": "กระดาษ", "กระดาษ": "ค้อน"}
            winner_move = v[0] if win_map[v[0]] == v[1] else v[1]
            winners_ids = [p_id for p_id, move in choices.items() if move == winner_move]

            if len(winners_ids) == 1:
                winner_id = winners_ids[0]
            else:
                # ถ้าชนะหลายคน ให้ดวลกันต่อในหมู่คนชนะ
                new_players = [p for p in players if p.id in winners_ids]
                for p_id in list(rooms.keys()):
                    if p_id not in winners_ids:
                        await rooms[p_id].delete()
                        del rooms[p_id]
                players = new_players
                for room in rooms.values(): await room.send("⚔️ เหลือแค่พวกมึงที่เข้ารอบ ดวลกันต่อจนกว่าจะเหลือแชมป์คนเดียว!")
        except: break

    if winner_id:
        user_data[winner_id] = user_data.get(winner_id, 0) + 100
        await announce_score(ctx, f"🏆 **แชมป์ RPS:** {bot.get_user(winner_id).name} รับไป 100 แต้ม")
        for room in rooms.values(): await room.delete()

# --- 2. เกมการพนันนรก (!gamble) โอกาสเสีย 70% + ปากหมา ---
@bot.command()
async def gamble(ctx, amount: int):
    if amount <= 0: return await ctx.send("ลงแต้มโง่ๆ แบบนี้ไปนอนไป๊!")

    current_pts = user_data.get(ctx.author.id, 0)
    if current_pts < amount:
        return await ctx.send(f"แต้มไม่มีแล้วยังจะเปรี้ยว! มึงมีแค่ {current_pts} แต้ม ไปหาเพิ่มมาไป๊!")

    await ctx.send(f"🎲 {ctx.author.name} กำลังเสี่ยงดวง {amount} แต้ม... รอลุ้นความพินาศ...")
    await asyncio.sleep(2)

    if random.random() < 0.3: # ชนะ 30%
        user_data[ctx.author.id] += amount
        await ctx.send(f"✅ เหี้ยดวงดีเฉย! มึงชนะได้มาอีก {amount} แต้ม")
        await announce_score(ctx, f"💰 {ctx.author.name} ดวงแข็งจัด ชนะการพนันได้ {amount} แต้ม")
    else: # แพ้ 70%
        user_data[ctx.author.id] -= amount
        roasts = [
            "กากจัด! เสียแต้มไปดิโง่ๆ", "สมน้ำหน้า ไอ้กระจอก! แต้มมึงหายไปแล้ว",
            "กระจอกกว่านี้มีอีกไหม? เอาแต้มมึงมาให้บอทกินซะ", "หมดตูดไปซะมึง! บอทสะใจว่ะ",
            "สภาพแบบนี้ อย่าหวังว่าจะรวย เสียแต้มฟรีไปดิ!",
            "ไม่มีดวงแล้วยังจะเล่นอีกนะมึง กลับไปนอนไป!",
            "สมน้ำหน้า ไอ้กระจอก! แต้มมึงหายไปแล้ว",
            "หมดตูดไปซะมึง! บอทสะใจว่ะ"
        ]
        await ctx.send(f"❌ {random.choice(roasts)} (เสีย {amount} แต้ม)")
        await announce_score(ctx, f"💀 {ctx.author.name} โดนบอทกินแต้มไป {amount} แต้ม")

# --- 3. ทายคำถาม (ห้องรวมแยก + 1 นาที + คำถามเพียบ) ---
@bot.command()
async def trivia(ctx):
    items = [
        {"q": "อะไรเอ่ย ยิ่งตัดยิ่งยาว?", "a": "ถนน"},
        {"q": "แบรนด์รถที่มีโลโก้เป็นรูปม้าพยศสีดำ พื้นหลังเหลือง?", "a": "ferrari"},
        {"q": "ประเทศที่พื้นที่กว้างที่สุดในโลก?", "a": "รัสเซีย"},
        {"q": "ปลาอะไรขี้เกียจที่สุดในโลก?", "a": "ปลาวาน"},
        {"q": "รถที่มีฉายาว่า 'ก๊อตซิลล่า' คือรุ่นอะไร?", "a": "gtr"},
        {"q": "อะไรเอ่ย มีฟันเป็นร้อยแต่ไม่เคี้ยวอาหาร?", "a": "หวี"},
        {"q": "มือถือรุ่นที่โด่งดังเรื่องซูมดวงจันทร์ของ Samsung?", "a": "s24"},
        {"q": "แบรนด์หรูที่มีโลโก้ตัว H บนเข็มขัด?", "a": "hermes"},
        {"q": "อะไรเอ่ย ยิ่งแก่งยิ่งคม?", "a": "มีด"},
        {"q": "แบรนด์รถที่มีสัญลักษณ์วงแหวน 4 วง?", "a": "audi"},
        {"q": "สัตว์อะไรชอบทำงานก่อสร้าง?", "a": "ตัวตุ่น"},
        {"q": "มดอะไรตัวใหญ่กว่ามดแดง?", "a": "มดดำ"},
        {"q": "กาอะไรที่บินไม่ได้?", "a": "กาฝาก"},
        {"q": "ยี่ห้อรถที่มีโลโก้เป็นตราดาว 3 แฉก?", "a": "benz"},
        {"q": "รถที่มีโลโก้เป็นรูปควาย (กระทิง) คือแบรนด์อะไร?", "a": "lamborghini"},
        {"q": "รถสายพันธุ์อเมริกันที่มีโลโก้เป็นรูปม้าวิ่ง (Mustang) คือแบรนด์อะไร?", "a": "ford"},
        {"q": "รถกระบะรุ่นที่เน้นความแรง 'เครื่อง 1.9' คือแบรนด์อะไร?", "a": "isuzu"},
        {"q": "รถที่มีฉายาว่า 'พยาบาท' หรือรถทรงครอบครัวยอดฮิตของ Toyota คือ?", "a": "fortuner"},
        {"q": "แบรนด์รถที่มีโลโก้เป็นรูปสายฟ้า?", "a": "opel"},
        {"q": "รถสปอร์ตญี่ปุ่นเจ้าของฉายา 'The Ghost' คือรุ่นอะไร?", "a": "supra"},
        {"q": "แบรนด์รถหรูที่มีสัญลักษณ์เป็นนางฟ้าหน้ารถ?", "a": "rolls royce"},
        {"q": "รถกระบะรุ่นที่มีโลโก้เป็นรูปแรด คือรุ่นอะไร?", "a": "revo"},
        {"q": "แบรนด์รถจีนที่เน้นรถไฟฟ้าและมีชื่อเหมือนแมว?", "a": "ora"},
        {"q": "รุ่นรถไฟฟ้าจากค่าย BYD ที่ตั้งชื่อตามแมวน้ำ?", "a": "seal"},
        {"q": "แบรนด์รถที่มีโลโก้เป็นตัว B มีปีก?", "a": "bentley"},
        {"q": "รถสปอร์ตค่ายดังที่มีโลโก้เป็นรูปกวางพยศ?", "a": "porsche"},
        {"q": "CPU ค่ายสีฟ้าคือค่ายอะไร?", "a": "intel"},
        {"q": "CPU ค่ายสีแดงคือค่ายอะไร?", "a": "amd"},
        {"q": "มือถือที่เคยขึ้นชื่อเรื่อง 'ปาหัวสุนัขไม่แตก' คือแบรนด์?", "a": "nokia"},
        {"q": "แบรนด์มือถือที่มีชื่อเดียวกับเมล็ดข้าว?", "a": "xiaomi"},
        {"q": "รุ่นมือถือพับได้ของ Samsung เรียกว่ารุ่นอะไร?", "a": "fold"},
        {"q": "หูฟังไร้สายของ Apple เรียกว่า?", "a": "airpods"},
        {"q": "โปรแกรมที่เอาไว้คุยกันของเกมเมอร์ตัวจริง?", "a": "discord"},
        {"q": "เครื่องเล่นเกมพกพาของ Nintendo คือรุ่น?", "a": "switch"},
        {"q": "ชื่อผู้สร้าง Microsoft คือใคร?", "a": "bill gates"},
        {"q": "โซเชียลมีเดียที่มีโลโก้เป็นตัว X คือ?", "a": "x"},
        {"q": "ประเทศที่ถูกเรียกว่าแดนปลาดิบ?", "a": "ญี่ปุ่น"},
        {"q": "ประเทศที่มีประชากรมากที่สุดในโลก?", "a": "อินเดีย"},
        {"q": "เมืองหลวงของประเทศอังกฤษคือ?", "a": "ลอนดอน"},
        {"q": "ประเทศที่มีชื่อเป็นอาหารชื่อดัง 'ไก่งวง'?", "a": "turkey"},
        {"q": "เกาะที่ใหญ่ที่สุดในโลกคือ?", "a": "กรีนแลนด์"},
        {"q": "ภูเขาที่สูงที่สุดในโลกชื่อว่า?", "a": "เอเวอเรสต์"},
        {"q": "ประเทศที่มีจิงโจ้เยอะที่สุด?", "a": "ออสเตรเลีย"},
        {"q": "หอคอยที่ตั้งอยู่ที่เมืองปารีส?", "a": "ไอเฟล"},
        {"q": "ประเทศที่มีสัญลักษณ์เป็นรูปเมเปิ้ล?", "a": "แคนาดา"},
        {"q": "อะไรเอ่ย มีขามากมายแต่เดินไม่ได้?", "a": "กางเกง"},
        {"q": "อะไรเอ่ย ยิ่งแห้งยิ่งเปียก?", "a": "ผ้าเช็ดตัว"},
        {"q": "ปลาอะไรมี 2 หน้า?", "a": "ปลาทู"},
        {"q": "อะไรเอ่ย เดินมาดีๆ พอหยุดปุ๊บ มีไฟขึ้นที่ก้น?", "a": "รถยนต์"},
        {"q": "มดอะไรมีเมียเยอะที่สุด?", "a": "มดคันไฟ"},
        {"q": "คนอะไรอยู่เฉยๆ ก็ต้องจ่ายเงิน?", "a": "คนค้างชำระ"},
        {"q": "ห้องอะไรมีคนอยู่เยอะที่สุดในโลก?", "a": "ห้องสมุด"},
        {"q": "สัตว์อะไรชอบทำงานก่อสร้าง?", "a": "ตัวตุ่น"},
        {"q": "อะไรเอ่ย มีเขี้ยวรอบตัวแต่ไม่เคยกัดใคร?", "a": "ซิป"},
        {"q": "กาอะไรเอ่ย กินแล้วไม่อิ่ม?", "a": "กาสะลอง"},
        {"q": "แบรนด์หรูที่มีโลโก้ตัว H ขนาดใหญ่บนเข็มขัด?", "a": "hermes"},
        {"q": "แบรนด์กระเป๋าที่มีลายตารางหมากรุกยอดฮิต?", "a": "louis vuitton"},
        {"q": "เครื่องดื่มชูกำลังที่มีโลโก้เป็นรูปวัวแดง 2 ตัวชนกัน?", "a": "red bull"},
        {"q": "กาแฟยี่ห้อดังที่มีโลโก้เป็นรูปนางเงือก?", "a": "starbucks"},
        {"q": "ร้านสะดวกซื้อที่มีเลข 7 อยู่หน้าร้าน?", "a": "7-eleven"},
        {"q": "แบรนด์ชุดกีฬาที่มีสัญลักษณ์เป็นรูป 3 ขีด?", "a": "adidas"},
        {"q": "แบรนด์ชุดกีฬาที่มีสัญลักษณ์เป็นรูปเครื่องหมายถูก?", "a": "nike"},
        {"q": "รองเท้ายี่ห้อดังที่มีโลโก้เป็นรูปดาวสีแดง?", "a": "converse"}

    ]

    q = random.choice(items)
    overwrites = {
        ctx.guild.default_role: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        ctx.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
    }
    room = await ctx.guild.create_text_channel(f"🎮-trivia-battle", overwrites=overwrites)

    await ctx.send(f"📢 **เปิดศึกทายของ!** ทุกคนรีบเข้าห้อง {room.mention} มีเวลา 1 นาที!")
    await room.send(f"❓ **คำถาม:** {q['q']} (ตอบถูกรับ 50 แต้ม)")

    def check(m): return m.channel == room and m.content.lower() == q['a'].lower()

    try:
        msg = await bot.wait_for('message', check=check, timeout=60.0)
        user_data[msg.author.id] = user_data.get(msg.author.id, 0) + 50
        await announce_score(ctx, f"🎉 {msg.author.name} ทายถูก! รับ 50 แต้ม")
        await room.send(f"🏆 {msg.author.mention} เก่งจัด! ตอบถูกคือ {q['a']}")
    except:
        await room.send(f"⏰ หมดเวลา! คำตอบคือ: {q['a']}")

    await asyncio.sleep(5); await room.delete()

# --- 4. เช็กแต้ม ---
@bot.command()
async def points(ctx):
    p = user_data.get(ctx.author.id, 0)
    await announce_score(ctx, f"📊 {ctx.author.name} มีแต้มสะสม: {p} แต้ม")
    await ctx.reply("💰 เช็กแต้มที่ห้อง 🏆-leaderboard")

keep_alive()
bot.run(TOKEN)
