from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler

from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons)

from config import credentials

chat_states = {}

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


chat_gpt = ChatGptService(credentials.chat_gpt_token)
app = ApplicationBuilder().token(credentials.telegram_token).build()

# Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler("command", handler_func))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("random", random))


# Зареєструвати обробник колбеку можна так:
# app.add_handler(CallbackQueryHandler(app_button, pattern="^app_.*"))
app.add_handler(CallbackQueryHandler(random_buttons, pattern="^random.*"))
app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
