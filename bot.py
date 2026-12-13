from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler

from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons)

from config import credentials
from telegram.ext import filters

chat_states = {}
gpt_services = {}
names = {
    "talk_cobain": "Куртом Кобейном",
    "talk_queen": "королевою Єлизаветою II",
    "talk_tolkien": "Джоном Толкіном",
    "talk_nietzsche": "Фрідріхом Ніцше",
    "talk_hawking": "Стівеном Гокінгом"
}
topics = {
        "quiz_prog": "🐍 Мова Python",
        "quiz_math": "🔢 Математика",
        "quiz_biology": "🧬 Біологія",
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
    elif chat_states[update.effective_chat.id] == "QUIZ":
        await quiz_answer(update, context)

async def talk_to_gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    response = await gpt_services[update.effective_user.id].add_message(update.message.text)
    await send_text_buttons(update, context, response, {
        "random_exit": "Закінчити",
    })

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)

    chat_states[update.effective_chat.id] = "TALK_CHOICE"

    await send_image(update, context, "talk")
    await send_text_buttons(update, context, load_message("talk"), {
        "talk_cobain": "1",
        "talk_queen": "2",
        "talk_tolkien": "3",
        "talk_nietzsche": "4",
        "talk_hawking": "5"
    })

async def plain_text_handler_talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if chat_states.get(update.effective_chat.id) != "TALK_CHOICE":
        return

    prompt_name = query.data

    prompt = load_prompt(prompt_name)
    name = names.get(prompt_name)

    gpt_services[update.effective_user.id].set_prompt(prompt)

    chat_states[update.effective_chat.id] = "GPT"

    await query.edit_message_reply_markup(reply_markup=None)

    await send_image(update, context, prompt_name)

    await send_text(update, context, f"Можеш починати розмову з {name}! 💬")

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.chat_data["correct_answers"] = 0
    context.chat_data["quiz_topic"] = None
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)
    chat_states[update.effective_chat.id] = "QUIZ"
    prompt = load_prompt("quiz")
    gpt_services[update.effective_user.id].set_prompt(prompt)
    await send_image(update, context, "quiz")
    await send_text_buttons(update, context, load_message("quiz"), {
        "quiz_prog": "🐍 Мова Python",
        "quiz_math": "🔢 Математика",
        "quiz_biology": "🧬 Біологія",
        "quiz_exit": "Головне меню"
    })

async def quiz_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if chat_states[update.effective_chat.id] != "QUIZ":
        return
    await query.edit_message_reply_markup(reply_markup=None)

    if query.data == "quiz_exit":
        await start(update, context)
        return

    if query.data in topics:
        context.chat_data["quiz_topic"] = topics.get(query.data)

    topic = context.chat_data["quiz_topic"]

    response = await gpt_services[update.effective_user.id].add_message(query.data)
    await send_text_buttons(update, context, f"Гарний вибір! Ви обрали тему: {topic}\n\n{response}", {
        "quiz_exit": "Головне меню"
    })

async def quiz_answer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    response = await gpt_services[update.effective_user.id].add_message(update.message.text)

    if response.strip().startswith("Правильно!"):
        context.chat_data["correct_answers"] += 1

    score = context.chat_data["correct_answers"]

    await send_text_buttons(update, context, f"{response}\n\nРахунок: {score}", {
        "quiz_more": "Ще",
        "quiz_exit": "Головне меню"
    })

chat_gpt = ChatGptService(credentials.chat_gpt_token)
app = ApplicationBuilder().token(credentials.telegram_token).build()

# Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler("command", handler_func))
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("random", random))
app.add_handler(CommandHandler("gpt", gpt))
app.add_handler(CommandHandler("talk", talk))
app.add_handler(CommandHandler("quiz", quiz))

app.add_handler(MessageHandler(filters.TEXT, plain_text_handler))

# Зареєструвати обробник колбеку можна так:
# app.add_handler(CallbackQueryHandler(app_button, pattern="^app_.*"))
app.add_handler(CallbackQueryHandler(random_buttons, pattern="^random.*"))
app.add_handler(CallbackQueryHandler(plain_text_handler_talk, pattern="^talk.*"))
app.add_handler(CallbackQueryHandler(quiz_buttons, pattern="^quiz.*"))

app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
