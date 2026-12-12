from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler

from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons)

from config import credentials
from telegram.ext import filters

chat_states = {}
gpt_services = {}
talk_prompts = {
    "1": "talk_cobain",
    "2": "talk_queen",
    "3": "talk_tolkien",
    "4": "talk_nietzsche",
    "5": "talk_hawking"
}
names = {
    "talk_cobain": "Куртом Кобейном",
    "talk_queen": "королевою Єлизаветою II",
    "talk_tolkien": "Джоном Толкіном",
    "talk_nietzsche": "Фрідріхом Ніцше",
    "talk_hawking": "Стівеном Гокінгом"
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_chat.id] =  "DEFAULT"
    text = load_message("main")
    await send_image(update, context, "main")
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        "start": "Головне меню",
        "random": "Дізнатися випадковий цікавий факт 🧠",
        "gpt": "Задати питання чату GPT 🤖",
        "talk": "Поговорити з відомою особистістю 👤",
        "quiz": "Взяти участь у квізі ❓"
        # Додати команду в меню можна так:
        # "command": "button text"

    })
async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_states[update.effective_chat.id] =  "RANDOM"
    await send_image(update, context, "random")

    await send_random_fact(update, context)

async def send_random_fact(update, context):
    text = load_message("random")
    msg = await send_text(update, context, text)

    prompt = load_prompt("random")
    chat_gpt.set_prompt(prompt)
    response = await chat_gpt.send_message_list()

    await send_text_buttons(update, context, response, {
        "random_next": "Хочу ще факт",
        "random_exit": "Закінчити"
    })

    await msg.delete()

async def random_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data == "random_next" and chat_states[query.message.chat.id] == "RANDOM":

       await send_random_fact(update, context)

    elif query.data == "random_exit":

        await start(update, context)

async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)
    chat_states[update.effective_chat.id] = "GPT"
    await send_image(update, context, "gpt")
    await send_text(update, context, load_message("gpt"))

async def plain_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_states[update.effective_chat.id] == "GPT":
        await talk_to_gpt(update, context)
    elif chat_states[update.effective_chat.id] == "TALK_CHOICE":
        await plain_text_handler_talk(update, context)

async def talk_to_gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    response = await gpt_services[update.effective_user.id].add_message(update.message.text)
    await send_text(update, context, response)

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)

    chat_states[update.effective_chat.id] = "TALK_CHOICE"

    await send_image(update, context, "talk")
    await send_text(update, context, load_message("talk"))

async def plain_text_handler_talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    users_choice = update.message.text.strip()
    if not users_choice.isdecimal() or int(users_choice) not in range(1, 6):
        await send_text(update, context, "Оберіть число від 1 до 5")
        return
    prompt_name = talk_prompts.get(users_choice)
    prompt = load_prompt(prompt_name)
    name = names.get(prompt_name)

    gpt_services[update.effective_user.id].set_prompt(prompt)

    chat_states[update.effective_chat.id] = "GPT"

    await send_image(update, context, talk_prompts.get(users_choice))

    await send_text(update, context, f"Можеш починати розмову з {name}! 💬")

chat_gpt = ChatGptService(credentials.chat_gpt_token)
app = ApplicationBuilder().token(credentials.telegram_token).build()

# Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler("command", handler_func))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("random", random))
app.add_handler(CommandHandler("gpt", gpt))
app.add_handler(CommandHandler("talk", talk))

app.add_handler(MessageHandler(filters.TEXT, plain_text_handler))

# Зареєструвати обробник колбеку можна так:
# app.add_handler(CallbackQueryHandler(app_button, pattern="^app_.*"))
app.add_handler(CallbackQueryHandler(random_buttons, pattern="^random.*"))
app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
