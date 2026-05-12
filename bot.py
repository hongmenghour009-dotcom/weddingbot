import asyncio
import sqlite3
import pandas as pd
import os
import re
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from PIL import Image, ImageDraw, ImageFont

TOKEN = "8397837299:AAE1qfe18zwq-bYDIcv1h2IrO6pz8sxyCiA"
ADMIN_PASSWORD = "1234"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ================= DB =================
def init_db():
    conn = sqlite3.connect("wedding.db")
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gifts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        amount REAL,
        currency TEXT,
        village TEXT,
        date TEXT
    )
    """)
    try:
        cursor.execute("ALTER TABLE gifts ADD COLUMN currency TEXT")
    except:
        pass
    conn.commit()
    conn.close()

init_db()

# ================= STATE & I18N =================
class Form(StatesGroup):
    name = State()
    amount = State()
    village = State()

class Admin(StatesGroup):
    login = State()

admin_auth = set()
user_lang = {}

def get_lang(uid):
    return user_lang.get(uid, "km")

strings = {
    "en": {
        "welcome": "💍 *Welcome to Wedding Bot* 💍\nManage your wedding gifts efficiently!\n\n💵 *Total USD:* ${usd:,.2f}\n🇰🇭 *Total Riel:* {riel:,}៛\n👥 *Total Guests:* {guests}",
        "btn_add": "➕ Add Guest",
        "btn_list": "📋 List",
        "btn_export": "📤 Export",
        "btn_lang": "🌐 ភាសាខ្មែរ",
        "btn_admin": "🔐 Admin Login",
        "btn_back": "🔙 Back to Menu",
        "btn_cancel": "🔙 Cancel",
        "admin_prompt": "🔐 *Admin Access*\nPlease enter the admin password:",
        "admin_ok": "✅ *Admin Access Granted!*",
        "admin_fail": "❌ Wrong password.",
        "enter_name": "👤 *Enter Guest Name:*",
        "enter_amount": "👤 Name: *{name}*\n\n💰 *Select Amount* (e.g. 50$, 20000៛):",
        "invalid_amount": "❌ Invalid format. Example: 50$, 20000៛",
        "enter_village": "💰 Amount: *{amount_str}{sym}*\n\n🏘 *Select or type Village:*",
        "vill_pp": "📍 Phnom Penh",
        "vill_sr": "📍 Siem Reap",
        "vill_other": "📍 Other",
        "success": "✅ *Guest added successfully!* 🎉",
        "no_data": "📭 No data available yet.",
        "no_more_data": "No more data!",
        "recent_guests": "📋 *Recent Guests:*\n\n",
        "page_info": "📄 Page {page} of {total_pages}",
        "prev": "⬅️ Prev",
        "next": "Next ➡️",
        "admin_req": "🔐 Admin access required!",
        "export_empty": "📭 No data to export.",
        "export_doc": "📊 *Exported Data*",
        "card_ty": "💍 THANK YOU 💍",
        "card_name": "Name: {name}",
        "card_gift": "Gift: {amount} {sym}",
        "card_village": "Village: {village}",
        "unknown_village": "Unknown"
    },
    "km": {
        "welcome": "💍 *សូមស្វាគមន៍មកកាន់ Wedding Bot* 💍\nគ្រប់គ្រងចំណងដៃមង្គលការរបស់អ្នកបានយ៉ាងងាយស្រួល!\n\n💵 *សរុប (USD):* ${usd:,.2f}\n🇰🇭 *សរុប (រៀល):* {riel:,}៛\n👥 *ចំនួនភ្ញៀវសរុប:* {guests}",
        "btn_add": "➕ បន្ថែមភ្ញៀវ",
        "btn_list": "📋 បញ្ជីរាយនាម",
        "btn_export": "📤 ទាញយកឯកសារ",
        "btn_lang": "🌐 English",
        "btn_admin": "🔐 ចូលគណនី Admin",
        "btn_back": "🔙 ត្រឡប់ទៅម៉ឺនុយដើម",
        "btn_cancel": "🔙 បោះបង់",
        "admin_prompt": "🔐 *ចូលគណនី Admin*\nសូមបញ្ចូលលេខសម្ងាត់:",
        "admin_ok": "✅ *ចូលគណនី Admin ជោគជ័យ!*",
        "admin_fail": "❌ លេខសម្ងាត់ខុស។",
        "enter_name": "👤 *សូមបញ្ចូលឈ្មោះភ្ញៀវ:*",
        "enter_amount": "👤 ឈ្មោះ: *{name}*\n\n💰 *ជ្រើសរើសទឹកប្រាក់* (ឧទាហរណ៍: 50$, 20000៛):",
        "invalid_amount": "❌ ទម្រង់មិនត្រឹមត្រូវ។ ឧទាហរណ៍: 50$, 20000៛",
        "enter_village": "💰 ទឹកប្រាក់: *{amount_str}{sym}*\n\n🏘 *ជ្រើសរើស ឬបញ្ចូលភូមិ:*",
        "vill_pp": "📍 ភ្នំពេញ",
        "vill_sr": "📍 សៀមរាប",
        "vill_other": "📍 ផ្សេងៗ",
        "success": "✅ *បានបន្ថែមភ្ញៀវដោយជោគជ័យ!* 🎉",
        "no_data": "📭 មិនទាន់មានទិន្នន័យទេ។",
        "no_more_data": "អស់ទិន្នន័យហើយ!",
        "recent_guests": "📋 *បញ្ជីរាយនាមភ្ញៀវថ្មីៗ:*\n\n",
        "page_info": "📄 ទំព័រ {page} នៃ {total_pages}",
        "prev": "⬅️ ថយក្រោយ",
        "next": "បន្ទាប់ ➡️",
        "admin_req": "🔐 តម្រូវឲ្យមានសិទ្ធិ Admin!",
        "export_empty": "📭 មិនមានទិន្នន័យត្រូវទាញយកទេ។",
        "export_doc": "📊 *ឯកសារទិន្នន័យចំណងដៃ*",
        "card_ty": "💍 សូមអរគុណ 💍",
        "card_name": "ឈ្មោះ: {name}",
        "card_gift": "ចំណងដៃ: {amount} {sym}",
        "card_village": "ភូមិ: {village}",
        "unknown_village": "មិនស្គាល់"
    }
}

def t(uid, key, **kwargs):
    lang = get_lang(uid)
    text = strings.get(lang, {}).get(key, key)
    if kwargs:
        return text.format(**kwargs)
    return text

def is_khmer(text):
    return bool(re.search(r'[\u1780-\u17FF]', text))

# ================= HELPER =================
def parse_amount(text):
    text = text.replace(",", "").strip()
    if "៛" in text or "r" in text.lower() or "រៀល" in text:
        text = text.replace("៛", "").replace("r", "").replace("R", "").replace("រៀល", "")
        return float(text), "RIEL"
    if "$" in text or "ដុល្លារ" in text:
        text = text.replace("$", "").replace("ដុល្លារ", "")
        return float(text), "USD"
    return float(text), "USD"

def get_welcome_text(uid):
    conn = sqlite3.connect("wedding.db")
    cursor = conn.cursor()
    cursor.execute("SELECT SUM(amount) FROM gifts WHERE currency='USD'")
    usd = cursor.fetchone()[0] or 0
    cursor.execute("SELECT SUM(amount) FROM gifts WHERE currency='RIEL'")
    riel = cursor.fetchone()[0] or 0
    cursor.execute("SELECT COUNT(*) FROM gifts")
    guests = cursor.fetchone()[0]
    conn.close()
    return t(uid, "welcome", usd=usd, riel=int(riel), guests=guests)

# ================= MENU =================
def menu(uid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid, "btn_add"), callback_data="add")],
        [InlineKeyboardButton(text=t(uid, "btn_list"), callback_data="list:0"),
         InlineKeyboardButton(text=t(uid, "btn_export"), callback_data="export")],
        [InlineKeyboardButton(text=t(uid, "btn_lang"), callback_data="lang"),
         InlineKeyboardButton(text=t(uid, "btn_admin"), callback_data="login")]
    ])

def back_menu_btn(uid):
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t(uid, "btn_back"), callback_data="back_menu")]])

def cancel_btn(uid):
    return [InlineKeyboardButton(text=t(uid, "btn_cancel"), callback_data="back_menu")]

@dp.message(Command("start"))
async def start(msg: types.Message, state: FSMContext):
    await state.clear()
    uid = msg.from_user.id
    if uid not in user_lang:
        user_lang[uid] = "km"
    text = get_welcome_text(uid)
    await msg.answer(text, reply_markup=menu(uid), parse_mode="Markdown")

@dp.callback_query(F.data == "back_menu")
async def back_menu(cb: types.CallbackQuery, state: FSMContext):
    await state.clear()
    uid = cb.from_user.id
    text = get_welcome_text(uid)
    await cb.message.edit_text(text, reply_markup=menu(uid), parse_mode="Markdown")
    await cb.answer()

@dp.callback_query(F.data == "lang")
async def toggle_lang(cb: types.CallbackQuery):
    uid = cb.from_user.id
    user_lang[uid] = "en" if get_lang(uid) == "km" else "km"
    text = get_welcome_text(uid)
    await cb.message.edit_text(text, reply_markup=menu(uid), parse_mode="Markdown")
    await cb.answer()

# ================= LOGIN =================
@dp.callback_query(F.data == "login")
async def login(cb: types.CallbackQuery, state: FSMContext):
    uid = cb.from_user.id
    await state.set_state(Admin.login)
    await cb.message.edit_text(t(uid, "admin_prompt"), parse_mode="Markdown", reply_markup=back_menu_btn(uid))
    await cb.answer()

@dp.message(Admin.login)
async def process_login(msg: types.Message, state: FSMContext):
    uid = msg.from_user.id
    if msg.text == ADMIN_PASSWORD:
        admin_auth.add(uid)
        await msg.answer(t(uid, "admin_ok"), reply_markup=menu(uid), parse_mode="Markdown")
        await state.clear()
    else:
        await msg.answer(t(uid, "admin_fail"))

# ================= ADD FLOW =================
@dp.callback_query(F.data == "add")
async def add(cb: types.CallbackQuery, state: FSMContext):
    uid = cb.from_user.id
    await state.set_state(Form.name)
    await cb.message.edit_text(t(uid, "enter_name"), parse_mode="Markdown", reply_markup=back_menu_btn(uid))
    await cb.answer()

@dp.message(Form.name)
async def process_name(msg: types.Message, state: FSMContext):
    uid = msg.from_user.id
    name = msg.text
    
    # Auto-detect Khmer Language!
    if is_khmer(name):
        user_lang[uid] = "km"
    elif re.search(r'[A-Za-z]', name) and not is_khmer(name):
        user_lang[uid] = "en"
        
    await state.update_data(name=name)
    await state.set_state(Form.amount)
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="20$", callback_data="amt_20$"),
         InlineKeyboardButton(text="50$", callback_data="amt_50$"),
         InlineKeyboardButton(text="100$", callback_data="amt_100$")],
        [InlineKeyboardButton(text="20,000៛", callback_data="amt_20000r"),
         InlineKeyboardButton(text="50,000៛", callback_data="amt_50000r"),
         InlineKeyboardButton(text="100,000៛", callback_data="amt_100000r")],
        cancel_btn(uid)
    ])
    await msg.answer(t(uid, "enter_amount", name=name), reply_markup=kb, parse_mode="Markdown")

@dp.message(Form.amount)
async def process_amount(msg: types.Message, state: FSMContext):
    uid = msg.from_user.id
    try:
        amount, currency = parse_amount(msg.text)
        await process_amount_value(msg.answer, uid, state, amount, currency)
    except ValueError:
        await msg.answer(t(uid, "invalid_amount"))

@dp.callback_query(F.data.startswith("amt_"))
async def amount_btn(cb: types.CallbackQuery, state: FSMContext):
    uid = cb.from_user.id
    val = cb.data.split("_")[1]
    amount, currency = parse_amount(val)
    await process_amount_value(cb.message.edit_text, uid, state, amount, currency)
    await cb.answer()

async def process_amount_value(send_method, uid, state: FSMContext, amount, currency):
    await state.update_data(amount=amount, currency=currency)
    await state.set_state(Form.village)
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(uid, "vill_pp"), callback_data="v_Phnom Penh")],
        [InlineKeyboardButton(text=t(uid, "vill_sr"), callback_data="v_Siem Reap")],
        [InlineKeyboardButton(text=t(uid, "vill_other"), callback_data="v_Other")],
        cancel_btn(uid)
    ])
    
    sym = "$" if currency == "USD" else "៛"
    amt_str = f"{amount:,.2f}".rstrip('0').rstrip('.') if currency == "USD" else f"{int(amount):,}"
    await send_method(t(uid, "enter_village", amount_str=amt_str, sym=sym), reply_markup=kb, parse_mode="Markdown")

@dp.message(Form.village)
async def process_village(msg: types.Message, state: FSMContext):
    await state.update_data(village=msg.text)
    await finalize_guest(msg, msg.from_user.id, state)

@dp.callback_query(F.data.startswith("v_"))
async def village_btn(cb: types.CallbackQuery, state: FSMContext):
    village = cb.data.split("_")[1]
    
    # Translate pre-defined village names to chosen language if needed, but it's okay to just use English for DB
    if village == "Phnom Penh":
        village_text = "ភ្នំពេញ" if get_lang(cb.from_user.id) == "km" else "Phnom Penh"
    elif village == "Siem Reap":
        village_text = "សៀមរាប" if get_lang(cb.from_user.id) == "km" else "Siem Reap"
    else:
        village_text = "ផ្សេងៗ" if get_lang(cb.from_user.id) == "km" else "Other"
        
    await state.update_data(village=village_text)
    await cb.message.delete()
    await finalize_guest(cb.message, cb.from_user.id, state)
    await cb.answer()

async def finalize_guest(message: types.Message, uid: int, state: FSMContext):
    data = await state.get_data()
    today = datetime.now().strftime("%Y-%m-%d")
    
    conn = sqlite3.connect("wedding.db")
    cursor = conn.cursor()
    cursor.execute("INSERT INTO gifts (name, amount, currency, village, date) VALUES (?,?,?,?,?)",
                   (data["name"], data["amount"], data["currency"],
                    data.get("village", t(uid, "unknown_village")), today))
    conn.commit()
    conn.close()

    # CARD GENERATION
    img = Image.new("RGB", (800, 400), (255, 240, 245))
    d = ImageDraw.Draw(img)
    
    # Check if Khmer is needed for the font
    lang = get_lang(uid)
    needs_khmer_font = is_khmer(data["name"]) or is_khmer(data.get("village", "")) or lang == "km"
    
    if needs_khmer_font:
        try:
            font = ImageFont.truetype("Leelawadee UI.ttf", 30)
            title_font = ImageFont.truetype("Leelawadee UI.ttf", 45)
        except IOError:
            try:
                font = ImageFont.truetype("DaunPenh.ttf", 35)
                title_font = ImageFont.truetype("DaunPenh.ttf", 55)
            except IOError:
                font = ImageFont.load_default()
                title_font = ImageFont.load_default()
    else:
        try:
            font = ImageFont.truetype("arial.ttf", 30)
            title_font = ImageFont.truetype("arial.ttf", 45)
        except IOError:
            font = ImageFont.load_default()
            title_font = ImageFont.load_default()
        
    d.text((260, 60), t(uid, "card_ty"), fill=(0, 0, 0), font=title_font)
    d.text((260, 160), t(uid, "card_name", name=data['name']), fill=(0, 0, 0), font=font)
    
    currency_symbol = "$" if data["currency"] == "USD" else "៛"
    if data["currency"] == "USD":
        formatted_amount = f"{data['amount']:,.2f}".rstrip('0').rstrip('.')
    else:
        formatted_amount = f"{int(data['amount']):,}"
    
    d.text((260, 220), t(uid, "card_gift", amount=formatted_amount, sym=currency_symbol), fill=(0, 0, 0), font=font)
    d.text((260, 280), t(uid, "card_village", village=data.get('village', t(uid, "unknown_village"))), fill=(100, 100, 100), font=font)
    
    file_path = f"card_{uid}.png"
    img.save(file_path)

    text = get_welcome_text(uid)
    await message.answer_photo(FSInputFile(file_path), caption=t(uid, "success"), parse_mode="Markdown")
    await message.answer(text, reply_markup=menu(uid), parse_mode="Markdown")
    await state.clear()
    
    if os.path.exists(file_path):
        os.remove(file_path)

# ================= LIST =================
PAGE = 5

@dp.callback_query(F.data.startswith("list:"))
async def list_data(cb: types.CallbackQuery):
    uid = cb.from_user.id
    page = int(cb.data.split(":")[1])
    
    conn = sqlite3.connect("wedding.db")
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM gifts")
    total_records = cursor.fetchone()[0]
    
    cursor.execute("SELECT name, amount, currency, village FROM gifts ORDER BY id DESC LIMIT ? OFFSET ?", (PAGE, page * PAGE))
    rows = cursor.fetchall()
    conn.close()

    if not rows and page == 0:
        await cb.message.edit_text(t(uid, "no_data"), reply_markup=back_menu_btn(uid))
        return
    elif not rows:
        await cb.answer(t(uid, "no_more_data"), show_alert=True)
        return

    text = t(uid, "recent_guests")
    for idx, (n, a, c, v) in enumerate(rows, start=page * PAGE + 1):
        amt_str = f"{a:,.2f}".rstrip('0').rstrip('.') if c == "USD" else f"{int(a):,}"
        sym = "$" if c == "USD" else "៛"
        text += f"*{idx}. {n}*\n└ 💰 {amt_str}{sym} | 📍 {v}\n\n"

    total_pages = max(1, (total_records + PAGE - 1) // PAGE)
    text += t(uid, "page_info", page=page + 1, total_pages=total_pages)

    btns = []
    if page > 0:
        btns.append(InlineKeyboardButton(text=t(uid, "prev"), callback_data=f"list:{page-1}"))
    if (page + 1) * PAGE < total_records:
        btns.append(InlineKeyboardButton(text=t(uid, "next"), callback_data=f"list:{page+1}"))
    
    kb = InlineKeyboardMarkup(inline_keyboard=[btns, [InlineKeyboardButton(text=t(uid, "btn_back"), callback_data="back_menu")]])

    try:
        await cb.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    except Exception:
        pass # Message is not modified
    await cb.answer()

# ================= EXPORT =================
@dp.callback_query(F.data == "export")
async def export(cb: types.CallbackQuery):
    uid = cb.from_user.id
    if uid not in admin_auth:
        await cb.answer(t(uid, "admin_req"), show_alert=True)
        return

    conn = sqlite3.connect("wedding.db")
    df = pd.read_sql_query("SELECT * FROM gifts", conn)
    conn.close()
    
    if df.empty:
        await cb.answer(t(uid, "export_empty"), show_alert=True)
        return

    file = "wedding_gifts.xlsx"
    df.to_excel(file, index=False)

    await cb.message.answer_document(FSInputFile(file), caption=t(uid, "export_doc"), parse_mode="Markdown")
    await cb.answer()
    
    if os.path.exists(file):
        os.remove(file)

# ================= RUN =================
async def main():
    print("💍 Wedding Bot is starting...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped")