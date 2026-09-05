from pathlib import Path
import os, time, telebot, threading
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

CUSTOMER_BOT_TOKEN = os.environ["CUSTOMER_BOT_TOKEN"]
ADMIN_BOT_TOKEN = os.environ["ADMIN_BOT_TOKEN"]
ADMIN_ID = "6245089232"

CASH_SYRIATEL = "093XXXXXXX"
CASH_SHAM = "099XXXXXXX"
USDT_WALLET = "TR7NHqjeKQxGTCi8q8DY4p21657p6m225B"

c_bot = telebot.TeleBot(CUSTOMER_BOT_TOKEN)
a_bot = telebot.TeleBot(ADMIN_BOT_TOKEN)

ADMIN_ACTIVITY_FILE = Path.home() / "admin_activity.txt"

def add_admin_activity(text):
    try:
        with ADMIN_ACTIVITY_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} | {text}\n")
    except Exception as e:
        print(f"Activity log error: {e}")

player_registry = {}  
u_state = {}


# ===== INTERNAL BALANCE SYSTEM =====
import json

BALANCES_FILE = Path.home() / "internal_balances.json"
BALANCE_REQUESTS_FILE = Path.home() / "balance_requests.json"

def load_json_file(path, default):
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"JSON load error: {e}")
    return default

internal_balances = load_json_file(BALANCES_FILE, {})
balance_requests = load_json_file(BALANCE_REQUESTS_FILE, {})

def save_balance_data():
    try:
        BALANCES_FILE.write_text(
            json.dumps(internal_balances, ensure_ascii=False),
            encoding="utf-8"
        )
    except Exception as e:
        print(f"Balance save error: {e}")

def save_request_data():
    try:
        BALANCE_REQUESTS_FILE.write_text(
            json.dumps(balance_requests, ensure_ascii=False),
            encoding="utf-8"
        )
    except Exception as e:
        print(f"Request save error: {e}")

def get_balance(user_id):
    return float(internal_balances.get(str(user_id), 0))

def change_balance(user_id, amount):
    key = str(user_id)
    internal_balances[key] = round(get_balance(user_id) + float(amount), 2)
    save_balance_data()
    return internal_balances[key]

def create_balance_request(user_id, request_type, amount):
    request_id = str(int(time.time() * 1000))
    balance_requests[request_id] = {
        "user_id": user_id,
        "type": request_type,
        "amount": float(amount),
        "status": "pending",
        "created": time.strftime("%Y-%m-%d %H:%M:%S")
    }
    save_request_data()
    return request_id

def balance_request_keyboard(request_id):
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(
        InlineKeyboardButton(
            "✅ قبول",
            callback_data=f"bal_accept_{request_id}"
        ),
        InlineKeyboardButton(
            "❌ رفض",
            callback_data=f"bal_reject_{request_id}"
        )
    )
    return mk

# ===== END INTERNAL BALANCE SYSTEM =====

def get_customer_menu():
    mk = InlineKeyboardMarkup(row_width=2)
    mk.add(InlineKeyboardButton('⚡ حساب ايشانسي وشحنه ⚡', callback_data='btn_player_hub'))
    mk.add(InlineKeyboardButton('👤 إنشاء حساب جديد', callback_data='btn_create_acc'))
    mk.add(InlineKeyboardButton('📩 شحن رصيد خارجي', callback_data='btn_deposit_main'), InlineKeyboardButton('📥 سحب رصيد خارجي', callback_data='btn_withdraw_main'))
    mk.add(InlineKeyboardButton('🏆 كود جائزة', callback_data='btn_code'), InlineKeyboardButton('🎁 إهداء صديق', callback_data='btn_gift'))
    mk.add(InlineKeyboardButton('💰 الإحالات', callback_data='btn_referral'))
    mk.add(InlineKeyboardButton('💬 إرسال رسالة للدعم', callback_data='btn_support'), InlineKeyboardButton('🧾 السجلات', callback_data='btn_history'))
    mk.add(InlineKeyboardButton('🔲 للتسلية', callback_data='btn_fun'))
    mk.add(InlineKeyboardButton('💸 استرداد آخر طلب سحب', callback_data='btn_refund'))
    mk.add(InlineKeyboardButton('🎁 العروض النشطة اليوم', callback_data='btn_offers'), InlineKeyboardButton('⚠️ شروط الاستخدام', callback_data='btn_terms'))
    return mk

def get_admin_dashboard():
    mk = InlineKeyboardMarkup(row_width=1)

    status_text = "🟢 يعمل" if not maintenance_mode else "🔴 متوقف"

    mk.add(
        InlineKeyboardButton(
            f"🤖 حالة بوت الزبائن: {status_text}",
            callback_data="adm_toggle_maintenance"
        ),
        InlineKeyboardButton(
            "📊 الإحصائيات العامة",
            callback_data="adm_sys_stats"
        ),
        InlineKeyboardButton(
            "👥 جميع اللاعبين",
            callback_data="adm_list_players"
        ),
        InlineKeyboardButton(
            "🔎 البحث عن مستخدم",
            callback_data="adm_search_user"
        ),
        InlineKeyboardButton(
            "📢 إرسال إعلان للجميع",
            callback_data="adm_broadcast"
        ),
        InlineKeyboardButton(
            "📝 سجل النشاطات",
            callback_data="adm_activity"
        ),
        InlineKeyboardButton(
            "🔄 تحديث اللوحة",
            callback_data="adm_refresh"
        )
    )

    return mk

@c_bot.message_handler(commands=['start'])
def customer_welcome(m):
    register_referral(m)
    u_id = m.from_user.id
    save_subscriber(u_id)

    if not is_subscribed(u_id):
        c_bot.send_message(
            m.chat.id,
            "🔒 *الاشتراك مطلوب أولاً*\n\n"
            "حتى تتمكن من استخدام البوت، يرجى الاشتراك في مجموعتنا الرسمية ثم الضغط على زر التحقق. ❤️",
            parse_mode="Markdown",
            reply_markup=subscription_keyboard()
        )
        return

    if not is_subscribed(u_id):
        c_bot.send_message(
            m.chat.id,
            "🔒 *الاشتراك مطلوب أولاً*\n\n"
            "حتى تتمكن من استخدام البوت، يرجى الاشتراك في مجموعتنا الرسمية ثم الضغط على زر التحقق. ❤️",
            parse_mode="Markdown",
            reply_markup=subscription_keyboard()
        )
        return

    if maintenance_mode:
        c_bot.send_message(
            m.chat.id,
            "🛠️ عذراً، البوت حالياً في وضع الصيانة.\\n\\n"
            "⏳ يرجى المحاولة لاحقاً، وشكراً لصبركم ❤️"
        )
        return
    u_state[u_id] = None
    remove_old = telebot.types.ReplyKeyboardRemove()
    c_bot.send_message(m.chat.id, "🔄 جاري تهيئة لوحة التحكم والخيارات المباشرة...", reply_markup=remove_old)
    c_bot.send_message(m.chat.id, f"🎪 **أهلاً بك في كاشيرة إيشانسي الاحترافية** 🎪\n\n🆔 أيدي حسابك: `{u_id}`\n\n👇 اضغط على الزر الشفاف المطلوب مباشرة من الشاشة:", reply_markup=get_customer_menu(), parse_mode="Markdown")

@c_bot.callback_query_handler(func=lambda call: call.data.startswith('btn_') or call.data == 'check_subscription')
def handle_customer_clicks(call):
    u_id = call.from_user.id
    data = call.data

    if data == "check_subscription":
        if is_subscribed(u_id):
            c_bot.answer_callback_query(
                call.id,
                "✅ تم التحقق! أهلاً بك ❤️",
                show_alert=True
            )
            c_bot.send_message(
                u_id,
                "🎉 تم التحقق من اشتراكك بنجاح!\n\nيمكنك الآن استخدام البوت.",
                reply_markup=get_customer_menu()
            )
        else:
            c_bot.answer_callback_query(
                call.id,
                "❌ لم تشترك بالمجموعة بعد",
                show_alert=True
            )
        return

    if not is_subscribed(u_id):
        c_bot.answer_callback_query(
            call.id,
            "🔒 اشترك بالمجموعة أولاً ثم اضغط تحقق",
            show_alert=True
        )
        return

    if maintenance_mode:
        c_bot.answer_callback_query(
            call.id,
            "🛠️ البوت حالياً في وضع الصيانة",
            show_alert=True
        )
        return
    if data == "btn_gift":
        u_state[u_id] = "wait_gift_friend"
        c_bot.send_message(
            u_id,
            "🎁 *إهداء صديق*\n\n"
            "أرسل أيدي تليجرام الخاص بصديقك:",
            parse_mode="Markdown"
        )
        add_history(u_id, "🎁 فتح إهداء صديق")
        c_bot.answer_callback_query(call.id)
        return

    if data == "btn_code":
        u_state[u_id] = "wait_reward_code"
        c_bot.send_message(
            u_id,
            "🏆 *كود جائزة*\n\n"
            "أرسل كود الجائزة الذي لديك:",
            parse_mode="Markdown"
        )
        add_history(u_id, "🏆 فتح كود جائزة")
        c_bot.answer_callback_query(call.id)
        return

    if data == "btn_referral":
        bot_username = c_bot.get_me().username
        referral_link = f"https://t.me/{bot_username}?start=ref_{u_id}"
        info = referrals.get(u_id, {"referrer": None, "count": 0})
        count = info.get("count", 0)

        c_bot.send_message(
            u_id,
            f"💰 *نظام الإحالة*\n\n"
            f"🔗 رابط الإحالة الخاص بك:\n`{referral_link}`\n\n"
            f"👥 عدد الإحالات: *{count}*\n\n"
            "📤 شارك الرابط مع أصدقائك.",
            parse_mode="Markdown"
        )
        add_history(u_id, f"💰 عرض الإحالات: {count}")
        c_bot.answer_callback_query(call.id)
        return

    if data == "btn_history":
        history = user_history.get(u_id, [])

        if not history:
            msg = "🧾 *السجلات*\n\nلا يوجد لديك سجلات حالياً."
        else:
            lines = "\n".join(
                f"{i+1}. {item}" for i, item in enumerate(history[-20:])
            )
            msg = f"🧾 *آخر السجلات لديك:*\n\n{lines}"

        c_bot.send_message(u_id, msg, parse_mode="Markdown")
        c_bot.answer_callback_query(call.id)
        return

    if data == "btn_refund":
        add_history(u_id, "💸 طلب استرداد آخر طلب سحب")
        c_bot.send_message(
            u_id,
            "💸 *استرداد آخر طلب سحب*\n\n"
            "📩 تم إرسال طلب الاسترداد إلى الإدارة للمراجعة.\n\n"
            "⏳ سيتم التحقق من آخر عملية سحب والتواصل معك بعد المراجعة.",
            parse_mode="Markdown"
        )
        try:
            a_bot.send_message(
                ADMIN_ID,
                f"💸 *طلب استرداد آخر طلب سحب*\\n\\n"
                f"👤 أيدي الزبون: `{u_id}`\\n"
                "📩 الزبون طلب استرداد آخر عملية سحب.\\n"
                "⚠️ يرجى مراجعة العملية يدوياً.",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Refund admin notification error: {e}")
        c_bot.answer_callback_query(call.id, "✅ تم إرسال طلب الاسترداد")
        return

    if data == "btn_offers":
        add_history(u_id, "🎁 عرض العروض النشطة اليوم")
        c_bot.send_message(
            u_id,
            "🎁 *العروض النشطة اليوم*\n\n"
            "🔥 سيتم عرض جميع العروض المفعّلة حالياً هنا.\n\n"
            "📢 تابع البوت لمعرفة العروض الجديدة أولاً بأول.",
            parse_mode="Markdown"
        )
        c_bot.answer_callback_query(call.id)
        return

    if data == "btn_terms":
        add_history(u_id, "⚠️ عرض شروط الاستخدام")
        c_bot.send_message(
            u_id,
            "⚠️ *شروط الاستخدام*\n\n"
            "1️⃣ يجب إدخال البيانات المطلوبة بشكل صحيح.\n\n"
            "2️⃣ جميع طلبات الشحن والسحب تخضع للمراجعة قبل التنفيذ.\n\n"
            "3️⃣ الإدارة غير مسؤولة عن الأخطاء الناتجة عن إدخال بيانات خاطئة.\n\n"
            "4️⃣ يمنع استخدام البوت في أي عمليات احتيالية أو مخالفة.\n\n"
            "5️⃣ يحق للإدارة رفض أو تعليق أي طلب مخالف للشروط.\n\n"
            "6️⃣ باستخدامك للبوت فأنت توافق على هذه الشروط.",
            parse_mode="Markdown"
        )
        c_bot.answer_callback_query(call.id)
        return

    if data == 'btn_player_hub':
        if u_id in player_registry:
            profile = player_registry[u_id]
            c_bot.send_message(u_id, f"⚡ **لوحة تحكم حسابك الخاص** ⚡\n\n👤 اسم حسابك المسجل: `{profile['u']}`\n🔑 رمز الحساب: `{profile['p']}`")
        else:
            c_bot.send_message(u_id, "⚠️ لا يوجد حساب لاعب مسجل باسمك! اضغط على زر **[ 👤 إنشاء حساب جديد ]** بالرئيسية أولاً.")
    elif data == 'btn_support':
        u_state[u_id] = "wait_support"
        c_bot.send_message(
            u_id,
            "💬 *الدعم الفني*\n\nاكتب رسالتك الآن، وسيتم إرسالها إلى فريق الإدارة.",
            parse_mode="Markdown"
        )
    elif data == 'btn_create_acc':
        u_state[u_id] = "wait_username"

        try:
            import subprocess
            subprocess.Popen([
                "/data/data/com.termux/files/home/bin/rish",
                "-c",
                'am start -a android.intent.action.VIEW -d "https://agents.ichancy.com/dashboard" com.android.chrome'
            ])

            c_bot.send_message(
                u_id,
                "👤 أدخل اسم المستخدم الذي تريده:"
            )

        except Exception as e:
            c_bot.send_message(
                u_id,
                f"❌ تعذر فتح Chrome:\n`{e}`",
                parse_mode="Markdown"
            )

    elif data == 'btn_deposit_main':
        mk_dep = InlineKeyboardMarkup(row_width=1)
        mk_dep.add(
            InlineKeyboardButton('📱 شحن عبر سيريتل كاش', callback_data='btn_dep_method_syriatel'),
            InlineKeyboardButton('🏢 شحن عبر شام كاش', callback_data='btn_dep_method_sham'),
            InlineKeyboardButton('🪙 شحن عبر محفظة USDT', callback_data='btn_dep_method_usdt')
        )
        c_bot.send_message(u_id, "📩 **يرجى اختيار طريقة شحن الحساب المباشرة المتاحة:**", reply_markup=mk_dep)
    elif data.startswith('btn_dep_method_'):
        method = data.replace('btn_dep_method_', '')
        u_state[u_id] = f"wait_dep_text_{method}"
        wallet_info = CASH_SYRIATEL if method == "syriatel" else CASH_SHAM if method == "sham" else USDT_WALLET
        dep_msg = f"📥 **طلب شحن حساب إيشانسي مباشرة عبر [{method.upper()}]**\n\nقم بالتحويل إلى الرقم التالي:\n`{wallet_info}`\n\nأرسل رسالة بالصيغة:\n(الحساب + مسافة + المبلغ + مسافة + رقم العملية)"
        c_bot.send_message(u_id, dep_msg, parse_mode="Markdown")
    elif data == 'btn_withdraw_main':
        mk_wd = InlineKeyboardMarkup(row_width=1)
        mk_wd.add(
            InlineKeyboardButton('📱 سحب عبر سيريتل كاش', callback_data='btn_wd_method_syriatel'),
            InlineKeyboardButton('🏢 سحب عبر شام كاش', callback_data='btn_wd_method_sham'),
            InlineKeyboardButton('🪙 سحب عبر محفظة USDT', callback_data='btn_wd_method_usdt')
        )
        c_bot.send_message(u_id, "📥 **يرجى اختيار طريقة استلام السحب:**", reply_markup=mk_wd)
    elif data.startswith('btn_wd_method_'):
        method = data.replace('btn_wd_method_', '')
        u_state[u_id] = f"wait_wd_text_{method}"
        c_bot.send_message(u_id, f"📥 **طلب سحب رصيد مباشر عبر [{method.upper()}]**\n\nأرسل رسالة بالصيغة:\n(الحساب + مسافة + المبلغ + مسافة + رقم محفظتك)")
    c_bot.answer_callback_query(call.id)


@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "wait_gift_friend")
def process_gift_friend(m):
    u_id = m.from_user.id
    target = (m.text or "").strip()

    if not target:
        c_bot.reply_to(m, "❌ أرسل أيدي صديق صحيح.")
        return

    u_state[u_id] = None
    add_history(u_id, f"🎁 محاولة إهداء صديق: {target}")

    c_bot.send_message(
        u_id,
        "🎁 تم تسجيل طلب إهداء الصديق بنجاح.\n\n"
        f"👤 المستلم: `{target}`",
        parse_mode="Markdown"
    )


@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "wait_reward_code")
def process_reward_code(m):
    u_id = m.from_user.id
    code = (m.text or "").strip().upper()

    if not code:
        c_bot.reply_to(m, "❌ أرسل الكود.")
        return

    u_state[u_id] = None
    add_history(u_id, f"🏆 إدخال كود جائزة: {code}")

    valid_codes = {"WELCOME", "ICHANCY"}

    if code in valid_codes:
        c_bot.send_message(
            u_id,
            "🏆 تم قبول الكود بنجاح ✅\n\n"
            "سيتم تسجيله في حسابك ومراجعته من الإدارة."
        )
    else:
        c_bot.send_message(
            u_id,
            "❌ الكود غير صحيح أو منتهي الصلاحية."
        )

@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "wait_support")
def process_support(m):
    u_id = m.from_user.id
    text = (m.text or "").strip()

    if not text:
        c_bot.reply_to(m, "❌ أرسل رسالة نصية للدعم.")
        return

    username = m.from_user.username or "بدون معرف"
    name = m.from_user.first_name or "غير معروف"

    mk = InlineKeyboardMarkup()
    mk.add(InlineKeyboardButton("↩️ رد على الزبون", callback_data=f"support_reply_{u_id}"))

    admin_msg = (
        "💬 *رسالة جديدة للدعم*\n\n"
        f"👤 الاسم: {name}\n"
        f"🔹 المعرف: @{username}\n"
        f"🆔 ID: `{u_id}`\n\n"
        f"📩 الرسالة:\n{text}"
    )

    a_bot.send_message(ADMIN_ID, admin_msg, parse_mode="Markdown", reply_markup=mk)
    u_state[u_id] = None
    c_bot.send_message(u_id, "✅ تم إرسال رسالتك للدعم. سيتم الرد عليك قريباً.")

@a_bot.callback_query_handler(func=lambda call: call.data.startswith("support_reply_"))
def support_reply_click(call):
    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "❌ غير مسموح")
        return

    try:
        target_id = int(call.data.replace("support_reply_", ""))
        u_state[call.from_user.id] = f"support_reply_to_{target_id}"
        a_bot.send_message(ADMIN_ID, f"✍️ اكتب الآن ردك للزبون ID: `{target_id}`", parse_mode="Markdown")
        a_bot.answer_callback_query(call.id)
    except Exception as e:
        a_bot.answer_callback_query(call.id, "❌ حدث خطأ")
        print(f"Support reply error: {e}")

@a_bot.message_handler(func=lambda m: u_state.get(m.from_user.id, "").startswith("support_reply_to_"))
def process_admin_support_reply(m):
    if str(m.from_user.id) != ADMIN_ID:
        return

    state = u_state.get(m.from_user.id)
    target_id = int(state.replace("support_reply_to_", ""))
    text = (m.text or "").strip()

    if not text:
        a_bot.reply_to(m, "❌ اكتب رسالة نصية.")
        return

    try:
        c_bot.send_message(
            target_id,
            f"💬 *رد الدعم:*\n\n{text}",
            parse_mode="Markdown"
        )
        a_bot.send_message(ADMIN_ID, "✅ تم إرسال الرد للزبون.")
    except Exception as e:
        a_bot.send_message(ADMIN_ID, f"❌ تعذر إرسال الرد: {e}")

    u_state[m.from_user.id] = None

@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "wait_username")
def process_username(m):
    u_id = m.from_user.id
    username = (m.text or "").strip()

    if not username or " " in username:
        c_bot.reply_to(m, "❌ أدخل اسم مستخدم صحيح.")
        return

    u_state[u_id] = {"step": "wait_password", "username": username}

    c_bot.send_message(
        u_id,
        "🔑 الآن أدخل كلمة المرور التي تريدها:"
    )


@c_bot.message_handler(func=lambda m: isinstance(u_state.get(m.from_user.id), dict) and u_state[m.from_user.id].get("step") == "wait_password")
def process_password(m):
    u_id = m.from_user.id
    password = (m.text or "").strip()
    username = u_state[u_id]["username"]

    if not password or " " in password:
        c_bot.reply_to(m, "❌ أدخل كلمة مرور صحيحة.")
        return

    player_registry[u_id] = {"u": username, "p": password}
    u_state[u_id] = None

    c_bot.send_message(
        u_id,
        "شكراً لتعاملك معنا ❤️\\n\\n"
        "تم استلام طلبك ✅\\n\\n"
        "ثواني معدودة ويصبح الحساب جاهز 😌"
    )

    mk_admin = InlineKeyboardMarkup(row_width=1)
    mk_admin.add(
        InlineKeyboardButton(
            "✅ الحساب جاهز - إرسال البيانات للزبون",
            callback_data=f"account_ready_{u_id}"
        ),
        InlineKeyboardButton(
            "❌ الاسم غير صحيح - تعديل الطلب",
            callback_data=f"account_wrong_{u_id}"
        ),
        InlineKeyboardButton(
            "🔤 إضافة joe قبل الاسم",
            callback_data=f"account_joe_{u_id}"
        )
    )

    admin_msg = (
        "🆕 طلب إنشاء حساب جديد!\n\n"
        f"👤 المستخدم: `{username}`\n"
        f"🆔 تليجرام ID: `{u_id}`\n\n"
        "بعد إنشاء الحساب من الكاشيرة اضغط الزر بالأسفل."
    )


    a_bot.send_message(
        ADMIN_ID,
        admin_msg,
        parse_mode="Markdown",
        reply_markup=mk_admin
    )


@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) and u_state[m.from_user.id].startswith("wait_dep_text_"))
def collect_deposit_data(m):
    u_id = m.from_user.id
    method = u_state[u_id].replace("wait_dep_text_", "")
    u_state[u_id] = None

    try:
        player_u, amount, tx_id = m.text.split()
        amount_float = float(amount)

        if amount_float <= 0:
            c_bot.reply_to(m, "❌ المبلغ يجب أن يكون أكبر من صفر.")
            return

        request_id = create_balance_request(
            u_id,
            "deposit",
            amount_float
        )

        c_bot.reply_to(
            m,
            "✅ تم استلام تفاصيل الطلب بنجاح!\\n"
            "⏳ الطلب قيد مراجعة الإدارة."
        )

        admin_msg = (
            f"📩 *طلب شحن رصيد داخلي*\\n\\n"
            f"👤 اللاعب: `{player_u}`\\n"
            f"🆔 Telegram ID: `{u_id}`\\n"
            f"💵 الطريقة: *{method.upper()}*\\n"
            f"💰 المبلغ: `{amount_float:g}`\\n"
            f"🔢 رقم العملية: `{tx_id}`\\n"
            f"📝 رقم الطلب: `{request_id}`"
        )

        a_bot.send_message(
            ADMIN_ID,
            admin_msg,
            parse_mode="Markdown",
            reply_markup=balance_request_keyboard(request_id)
        )

    except ValueError:
        c_bot.reply_to(
            m,
            "❌ الصيغة غير صحيحة. أرسل البيانات بهذا الشكل:\\n"
            "اسم_اللاعب المبلغ رقم_العملية"
        )
    except Exception as e:
        print(f"Deposit request error: {e}")
        c_bot.reply_to(m, "❌ حدث خطأ أثناء إرسال الطلب.")

@c_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) and u_state[m.from_user.id].startswith("wait_wd_text_"))
def collect_withdraw_data(m):
    u_id = m.from_user.id
    method = u_state[u_id].replace("wait_wd_text_", "")
    u_state[u_id] = None
    try:
        player_u, amount, user_wallet_num = m.text.split()
        c_bot.reply_to(m, "✅ **تم استلام طلب السحب بنجاح!** جاري مراجعة الإدارة لتحويل أموالك.")
        admin_msg = f"📥 **طلب سحب أموال خارجي!**\n👤 اللاعب: `{player_u}`\n💵 الطريقة: **{method.upper()}**\n💰 المبلغ: `{amount}`\n📌 المحفظة: `{user_wallet_num}`"
        a_bot.send_message(ADMIN_ID, admin_msg, parse_mode="Markdown")
    except: c_bot.reply_to(m, "❌ خطأ بالصيغة.")


USER_HISTORY_FILE = Path.home() / "user_history.json"
REFERRAL_FILE = Path.home() / "referrals.txt"

try:
    import json
    user_history = json.loads(USER_HISTORY_FILE.read_text()) if USER_HISTORY_FILE.exists() else {}
    user_history = {int(k): v for k, v in user_history.items()}
except Exception:
    user_history = {}

try:
    import json
    referrals = json.loads(REFERRAL_FILE.read_text()) if REFERRAL_FILE.exists() else {}
    referrals = {int(k): v for k, v in referrals.items()}
except Exception:
    referrals = {}

def save_user_history():
    try:
        import json
        USER_HISTORY_FILE.write_text(json.dumps(user_history, ensure_ascii=False))
    except Exception:
        pass

def save_referrals():
    try:
        import json
        REFERRAL_FILE.write_text(json.dumps(referrals, ensure_ascii=False))
    except Exception:
        pass

def add_history(u_id, text):
    user_history.setdefault(u_id, [])
    user_history[u_id].append(text)
    user_history[u_id] = user_history[u_id][-20:]
    save_user_history()

def register_referral(m):
    u_id = m.from_user.id

    if u_id not in referrals:
        referrals[u_id] = {"referrer": None, "count": 0}

    parts = (m.text or "").split(maxsplit=1)

    if len(parts) > 1 and parts[1].startswith("ref_"):
        try:
            referrer_id = int(parts[1][4:])

            if referrer_id != u_id and referrals[u_id].get("referrer") is None:
                referrals[u_id]["referrer"] = referrer_id

                if referrer_id not in referrals:
                    referrals[referrer_id] = {"referrer": None, "count": 0}

                referrals[referrer_id]["count"] += 1
                save_referrals()
        except Exception:
            pass

MAINTENANCE_FILE = Path.home() / "maintenance.txt"

def load_maintenance():
    try:
        return MAINTENANCE_FILE.exists() and MAINTENANCE_FILE.read_text().strip() == "1"
    except Exception:
        return False

maintenance_mode = load_maintenance()

def save_maintenance():
    try:
        MAINTENANCE_FILE.write_text("1" if maintenance_mode else "0")
    except Exception as e:
        print(f"Maintenance save error: {e}")

def notify_all_customers(text):
    sent = 0
    failed = 0

    for customer_id in list(subscribers):
        try:
            c_bot.send_message(customer_id, text)
            sent += 1
        except Exception:
            failed += 1

    return sent, failed

REQUIRED_GROUP = "@JAichancy"

def is_subscribed(user_id):
    try:
        member = c_bot.get_chat_member(REQUIRED_GROUP, user_id)
        return member.status in ("creator", "administrator", "member")
    except Exception as e:
        print(f"Subscription check error: {e}")
        return False

def subscription_keyboard():
    mk = InlineKeyboardMarkup(row_width=1)
    mk.add(
        InlineKeyboardButton(
            "📢 اشترك بالمجموعة",
            url="https://t.me/JAichancy"
        ),
        InlineKeyboardButton(
            "✅ تحقق من الاشتراك",
            callback_data="check_subscription"
        )
    )
    return mk

SUBSCRIBERS_FILE = Path.home() / "subscribers.txt"
subscribers = set()

if SUBSCRIBERS_FILE.exists():
    try:
        subscribers = {
            int(x.strip())
            for x in SUBSCRIBERS_FILE.read_text().splitlines()
            if x.strip().isdigit()
        }
    except Exception:
        subscribers = set()

def save_subscriber(user_id):
    if user_id not in subscribers:
        subscribers.add(user_id)
        try:
            SUBSCRIBERS_FILE.write_text(
                "\n".join(str(x) for x in sorted(subscribers))
            )
        except Exception as e:
            print(f"Subscriber save error: {e}")

ANNOUNCEMENT_FILE = Path.home() / "announcement.txt"

DEFAULT_ANNOUNCEMENT = """🔔 تنبيه إداري

شكراً لتعاملكم معنا ❤️

سيتم إرسال أي تحديثات أو تنبيهات مهمة عبر هذا البوت."""

def load_announcement():
    if ANNOUNCEMENT_FILE.exists():
        return ANNOUNCEMENT_FILE.read_text().strip()
    return DEFAULT_ANNOUNCEMENT

@a_bot.callback_query_handler(func=lambda call: call.data == "adm_broadcast")
def admin_broadcast(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    u_state[call.from_user.id] = "admin_broadcast_message"

    a_bot.answer_callback_query(call.id)
    a_bot.send_message(
        ADMIN_ID,
        f"📢 إرسال رسالة للجميع\\n\\n"
        f"👥 عدد المشتركين المسجلين: {len(subscribers)}\\n\\n"
        "✍️ أرسل الآن الرسالة التي تريد إرسالها للجميع:"
    )


@a_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "admin_broadcast_message")
def process_admin_broadcast(m):
    if str(m.from_user.id) != ADMIN_ID:
        return

    text = (m.text or "").strip()

    if not text:
        a_bot.reply_to(m, "❌ الرسالة فارغة. أرسل نصاً.")
        return

    u_state[m.from_user.id] = None

    sent = 0
    failed = 0

    for customer_id in list(subscribers):
        try:
            c_bot.send_message(customer_id, text)
            sent += 1
        except Exception:
            failed += 1

    a_bot.send_message(
        ADMIN_ID,
        f"📢 انتهى الإرسال للجميع.\\n\\n"
        f"👥 إجمالي المشتركين: {len(subscribers)}\\n"
        f"✅ تم الإرسال: {sent}\\n"
        f"❌ فشل الإرسال: {failed}"
    )

@a_bot.callback_query_handler(func=lambda call: call.data == "adm_edit_announcement")
def edit_announcement(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    u_state[call.from_user.id] = "admin_edit_announcement"

    a_bot.answer_callback_query(call.id)
    a_bot.send_message(
        ADMIN_ID,
        "✏️ أرسل نص الإعلان الجديد الآن:"
    )

@a_bot.message_handler(func=lambda m: u_state.get(m.from_user.id) == "admin_edit_announcement")
def save_announcement(m):
    if str(m.from_user.id) != ADMIN_ID:
        return

    text = (m.text or "").strip()

    if not text:
        a_bot.reply_to(m, "❌ الإعلان فارغ.")
        return

    ANNOUNCEMENT_FILE.write_text(text)
    u_state[m.from_user.id] = None

    a_bot.send_message(
        ADMIN_ID,
        "✅ تم حفظ الإعلان الجديد بشكل دائم.\n\n" + text
    )

@a_bot.callback_query_handler(func=lambda call: call.data == "adm_send_announcement")
def send_saved_announcement(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    text = load_announcement()

    sent = 0
    failed = 0

    for customer_id in list(player_registry.keys()):
        try:
            c_bot.send_message(
                customer_id,
                text,
                parse_mode="Markdown"
            )
            sent += 1
        except Exception:
            failed += 1

    a_bot.answer_callback_query(call.id)

    a_bot.send_message(
        ADMIN_ID,
        f"📢 انتهى الإرسال.\n\n"
        f"✅ تم الإرسال: {sent}\n"
        f"❌ فشل الإرسال: {failed}"
    )


@a_bot.message_handler(commands=['start', 'admin'])
def admin_welcome(m):
    if str(m.from_user.id) == ADMIN_ID:
        a_bot.send_message(m.chat.id, "👑 **مرحباً بك يا مدير المنظومة في بوت التحكم الإداري المستقل**", reply_markup=get_admin_dashboard())

@a_bot.callback_query_handler(func=lambda call: call.data.startswith("account_wrong_"))
def account_wrong(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    try:
        customer_id = int(call.data.replace("account_wrong_", ""))

        if customer_id not in player_registry:
            a_bot.answer_callback_query(call.id, "❌ الحساب غير موجود")
            return

        u_state[customer_id] = "wait_username"

        c_bot.send_message(
            customer_id,
            "⚠️ اسم المستخدم الذي اخترته غير صحيح أو غير مقبول.\\n\\n"
            "👤 يرجى إرسال اسم مستخدم جديد:"
        )

        a_bot.answer_callback_query(
            call.id,
            "✅ تم إرسال طلب تعديل الاسم للزبون"
        )

    except Exception as e:
        a_bot.answer_callback_query(call.id, "❌ حدث خطأ")
        a_bot.send_message(ADMIN_ID, f"❌ الخطأ: {e}")


@a_bot.callback_query_handler(func=lambda call: call.data.startswith("account_joe_"))
def account_joe(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    try:
        customer_id = int(call.data.replace("account_joe_", ""))
        profile = player_registry.get(customer_id)

        if not profile:
            a_bot.answer_callback_query(call.id, "❌ الحساب غير موجود")
            return

        old_username = profile["u"]

        if old_username.lower().startswith("joe"):
            new_username = old_username
        else:
            new_username = "joe" + old_username

        profile["u"] = new_username

        u_state[customer_id] = None

        c_bot.send_message(
            customer_id,
            "⚠️ تم تعديل اسم المستخدم المطلوب.\\n\\n"
            f"👤 الاسم الجديد: `{new_username}`\\n\\n"
            "ثواني معدودة ويصبح الحساب جاهز 😌",
            parse_mode="Markdown"
        )

        a_bot.answer_callback_query(
            call.id,
            f"✅ تم تعديل الاسم إلى {new_username}"
        )

        a_bot.send_message(
            ADMIN_ID,
            f"🔤 تم تعديل اسم اللاعب `{customer_id}` إلى `{new_username}`.\\n"
            "يمكنك الآن إنشاء الحساب بهذا الاسم.",
            parse_mode="Markdown"
        )

    except Exception as e:
        a_bot.answer_callback_query(call.id, "❌ حدث خطأ")
        a_bot.send_message(ADMIN_ID, f"❌ الخطأ: {e}")


@a_bot.callback_query_handler(func=lambda call: call.data.startswith("account_ready_"))
def account_ready(call):
    if str(call.from_user.id) != ADMIN_ID:
        return

    try:
        customer_id = int(call.data.replace("account_ready_", ""))
        profile = player_registry.get(customer_id)

        if not profile:
            a_bot.answer_callback_query(call.id, "❌ الحساب غير موجود")
            return

        username = profile["u"]
        password = profile["p"]

        c_bot.send_message(
            customer_id,
            "🎉 تم إنشاء حسابك بنجاح!\\n\\n"
            f"👤 اسم المستخدم: `{username}`\\n"
            f"🔑 كلمة المرور: `{password}`\\n\\n"
            "يمكنك الآن الدخول إلى حسابك والاستفادة من خدمات الكاشيرة.",
            parse_mode="Markdown"
        )

        a_bot.answer_callback_query(call.id, "✅ تم إرسال بيانات الحساب للزبون")
        a_bot.send_message(
            ADMIN_ID,
            f"✅ تم إرسال بيانات الحساب إلى الزبون `{customer_id}`.",
            parse_mode="Markdown"
        )

    except Exception as e:
        a_bot.answer_callback_query(call.id, "❌ حدث خطأ")
        a_bot.send_message(ADMIN_ID, f"❌ الخطأ: {e}")



@a_bot.callback_query_handler(func=lambda call: call.data == "adm_toggle_maintenance")
def admin_toggle_maintenance(call):
    global maintenance_mode

    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "❌ غير مسموح")
        return

    if not maintenance_mode:
        # إيقاف البوت
        maintenance_mode = True
        save_maintenance()

        text = (
            "🛠️ *عذراً، البوت في وضع الصيانة.*\\n\\n"
            "⏳ يرجى الانتظار قليلاً، وسيتم إعلامكم عند عودة الخدمة."
        )

        sent, failed = notify_all_customers(text)

        a_bot.answer_callback_query(call.id, "🔴 تم وضع البوت بالصيانة")

        a_bot.send_message(
            ADMIN_ID,
            f"🔴 *تم إيقاف بوت الزبائن ووضعه بالصيانة.*\\n\\n"
            f"👥 المشتركين: {len(subscribers)}\\n"
            f"✅ تم إشعار: {sent}\\n"
            f"❌ فشل: {failed}",
            parse_mode="Markdown",
            reply_markup=get_admin_dashboard()
        )

    else:
        # تشغيل البوت
        maintenance_mode = False
        save_maintenance()

        text = (
            "❤️ *نعتذر على الإزعاج.*\\n\\n"
            "✅ يمكنكم الآن العودة إلى الموقع وجني الأرباح."
        )

        sent, failed = notify_all_customers(text)

        a_bot.answer_callback_query(call.id, "🟢 تم تشغيل البوت")

        a_bot.send_message(
            ADMIN_ID,
            f"🟢 *تم تشغيل بوت الزبائن من جديد.*\\n\\n"
            f"👥 المشتركين: {len(subscribers)}\\n"
            f"✅ تم إشعار: {sent}\\n"
            f"❌ فشل: {failed}",
            parse_mode="Markdown",
            reply_markup=get_admin_dashboard()
        )



@a_bot.callback_query_handler(func=lambda call: call.data == "adm_search_user")
def admin_search_user(call):
    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "❌ غير مسموح")
        return

    u_state[call.from_user.id] = "admin_search_user"

    a_bot.answer_callback_query(call.id)

    a_bot.send_message(
        call.from_user.id,
        "🔎 البحث عن مستخدم\n\nأرسل Telegram ID:"
    )


@a_bot.message_handler(
    func=lambda m: u_state.get(m.from_user.id) == "admin_search_user"
)
def process_admin_search_user(m):
    if str(m.from_user.id) != ADMIN_ID:
        return

    raw = (m.text or "").strip()

    if not raw.isdigit():
        a_bot.reply_to(m, "❌ أرسل ID رقمي صحيح.")
        return

    user_id = int(raw)
    u_state[m.from_user.id] = None

    profile = player_registry.get(user_id)

    if profile:
        username = profile.get("u", "غير معروف")
        text = (
            "🔎 معلومات المستخدم\n\n"
            f"🆔 ID: {user_id}\n"
            f"👤 الحساب: {username}\n"
            "📌 الحالة: حساب مسجل ✅"
        )
    else:
        text = (
            "🔎 معلومات المستخدم\n\n"
            f"🆔 ID: {user_id}\n"
            "⚠️ لا يوجد حساب لاعب مسجل لهذا المستخدم."
        )

    add_admin_activity(f"بحث عن المستخدم {user_id}")

    a_bot.send_message(
        m.chat.id,
        text,
        reply_markup=get_admin_dashboard()
    )


@a_bot.callback_query_handler(func=lambda call: call.data == "adm_activity")
def admin_activity(call):
    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "❌ غير مسموح")
        return

    a_bot.answer_callback_query(call.id)

    try:
        if ADMIN_ACTIVITY_FILE.exists():
            lines = ADMIN_ACTIVITY_FILE.read_text(
                encoding="utf-8"
            ).splitlines()
            lines = lines[-30:]
        else:
            lines = []

        if lines:
            text = "📝 آخر النشاطات:\n\n" + "\n".join(lines)
        else:
            text = "📝 سجل النشاطات\n\nلا يوجد نشاط مسجل حالياً."

    except Exception as e:
        text = f"❌ تعذر قراءة السجل:\n{e}"

    a_bot.send_message(
        call.from_user.id,
        text,
        reply_markup=get_admin_dashboard()
    )


@a_bot.callback_query_handler(func=lambda call: call.data == "adm_refresh")
def admin_refresh(call):
    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "🔄 تم التحديث")
        return

    a_bot.answer_callback_query(call.id, "🔄 تم تحديث اللوحة")

    a_bot.send_message(
        call.from_user.id,
        "👑 لوحة الإدارة المحدثة",
        reply_markup=get_admin_dashboard()
    )



# ===== INTERNAL BALANCE REQUESTS ADMIN =====
@a_bot.callback_query_handler(
    func=lambda call: call.data.startswith("bal_accept_")
    or call.data.startswith("bal_reject_")
)
def handle_balance_request(call):
    if str(call.from_user.id) != ADMIN_ID:
        a_bot.answer_callback_query(call.id, "❌ غير مسموح")
        return

    request_id = call.data.replace("bal_accept_", "").replace("bal_reject_", "")
    req = balance_requests.get(request_id)

    if not req:
        a_bot.answer_callback_query(call.id, "❌ الطلب غير موجود", show_alert=True)
        return

    if req.get("status") != "pending":
        a_bot.answer_callback_query(
            call.id,
            f"⚠️ الطلب تمت معالجته مسبقاً: {req.get('status')}",
            show_alert=True
        )
        return

    user_id = int(req["user_id"])
    amount = float(req["amount"])
    request_type = req["type"]

    if call.data.startswith("bal_accept_"):
        if request_type == "deposit":
            new_balance = change_balance(user_id, amount)
        elif request_type == "withdraw":
            current = get_balance(user_id)

            if amount > current:
                a_bot.answer_callback_query(
                    call.id,
                    "❌ رصيد الزبون غير كافٍ",
                    show_alert=True
                )
                return

            new_balance = change_balance(user_id, -amount)
        else:
            a_bot.answer_callback_query(call.id, "❌ نوع الطلب غير صحيح", show_alert=True)
            return

        req["status"] = "accepted"
        req["processed"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_request_data()

        try:
            c_bot.send_message(
                user_id,
                f"✅ *تم قبول طلبك*\n\n"
                f"💰 المبلغ: `{amount:g}`\n"
                f"💳 رصيدك الداخلي الآن: `{new_balance:g}`",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Customer balance notification error: {e}")

        try:
            a_bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=None
            )
        except Exception:
            pass

        a_bot.answer_callback_query(call.id, "✅ تم قبول الطلب")
        a_bot.send_message(
            ADMIN_ID,
            f"✅ تم قبول طلب الرصيد\n\n"
            f"👤 الزبون: `{user_id}`\n"
            f"💰 المبلغ: `{amount:g}`\n"
            f"💳 الرصيد الجديد: `{new_balance:g}`",
            parse_mode="Markdown"
        )

    else:
        req["status"] = "rejected"
        req["processed"] = time.strftime("%Y-%m-%d %H:%M:%S")
        save_request_data()

        try:
            c_bot.send_message(
                user_id,
                f"❌ *تم رفض طلبك*\n\n"
                f"💰 المبلغ: `{amount:g}`\n"
                "📩 يمكنك التواصل مع الدعم إذا كنت تعتقد أن هناك خطأ.",
                parse_mode="Markdown"
            )
        except Exception as e:
            print(f"Customer rejection notification error: {e}")

        try:
            a_bot.edit_message_reply_markup(
                call.message.chat.id,
                call.message.message_id,
                reply_markup=None
            )
        except Exception:
            pass

        a_bot.answer_callback_query(call.id, "❌ تم رفض الطلب")

# ===== END INTERNAL BALANCE REQUESTS ADMIN =====

@a_bot.callback_query_handler(func=lambda call: call.data.startswith('adm_'))
def handle_admin_clicks(call):
    u_id = call.from_user.id
    if str(u_id) != ADMIN_ID: return
    if call.data == 'adm_list_players':
        if not player_registry: a_bot.send_message(ADMIN_ID, "📋 لا يوجد لاعبين حالياً.")
        else:
            msg = "📋 **جدول اللعيبة المسجلين:**\n\n"
            for t_id, profile in player_registry.items(): msg += f"👤 اسم المستخدم: `{profile['u']}`\n🔑 الرمز: `{profile['p']}`\n🆔 ID: `{t_id}`\n\n"
            a_bot.send_message(ADMIN_ID, msg, parse_mode="Markdown")
    elif call.data == 'adm_sys_stats':
        a_bot.send_message(ADMIN_ID, f"📊 **إحصائيات المنظومة:** `{len(player_registry)}` لاعب.")
    a_bot.answer_callback_query(call.id)


@a_bot.message_handler(commands=['admin'])
def admin_panel(m):
    if str(m.from_user.id) != ADMIN_ID:
        a_bot.reply_to(m, "❌ غير مسموح لك باستخدام لوحة الإدارة.")
        return

    a_bot.send_message(
        m.chat.id,
        "👑 *لوحة تحكم الإدارة*\n\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🤖 إدارة بوت الزبائن\n"
        "👥 إدارة المستخدمين\n"
        "📊 الإحصائيات\n"
        "📢 الإعلانات\n"
        "📝 السجلات\n"
        "━━━━━━━━━━━━━━━━━━\n\n"
        "اختر العملية المطلوبة 👇",
        parse_mode="Markdown",
        reply_markup=get_admin_dashboard()
    )





# ===== GROUP PROTECTION =====
@c_bot.message_handler(content_types=["new_chat_members","left_chat_member"])
def delete_join_leave(message):
    try:
        c_bot.delete_message(message.chat.id, message.message_id)
    except Exception as e:
        print(f"Group cleanup error: {e}")

@c_bot.message_handler(func=lambda m: m.chat.type in ("group","supergroup") and str(m.from_user.id) != ADMIN_ID, content_types=["text","photo","video","document","audio","voice","animation","sticker","contact","location","venue","poll","dice"])
def delete_member_message(message):
    try:
        c_bot.delete_message(message.chat.id, message.message_id)
    except Exception as e:
        print(f"Group protection error: {e}")
# ===== END GROUP PROTECTION =====
def run_c(): c_bot.infinity_polling()
def run_a(): a_bot.infinity_polling()
threading.Thread(target=run_c).start()
threading.Thread(target=run_a).start()
print("🚀 المنظومة المزدوجة المستقلة تعمل بالخلفية بنجاح...")
