from html import escape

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
    "talk_queen": "Королевою Єлизаветою II",
    "talk_tolkien": "Джоном Толкіном",
    "talk_nietzsche": "Фрідріхом Ніцше",
    "talk_hawking": "Стівеном Гокінгом"
}
topics = {
        "quiz_prog": "🐍 Мова Python",
        "quiz_math": "🔢 Математика",
        "quiz_biology": "🧬 Біологія",
    }
recommend_names = {
    "recommend_film": "🎬 Фільми",
    "recommend_book": "📚 Книги",
    "recommend_music": "🎵 Музика"
}
categories = {
    "recommend_film": "🎬 Фільми",
    "recommend_book": "📚 Книги",
    "recommend_music": "🎵 Музика",
    "recommend_exit": "🏠 Головне меню"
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
        "quiz": "Взяти участь у квізі ❓",
        "recommend": "Підібрати рекомендацію 🎯"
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
    elif chat_states[update.effective_chat.id] == "RECOMMEND":
        await recommend_chat(update, context)

async def talk_to_gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    response = await gpt_services[update.effective_user.id].add_message(update.message.text)
    await send_text_buttons(update, context, response, {
        "random_exit": "Закінчити",
    })

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)

    chat_states[update.effective_chat.id] = "TALK_CHOICE"

    await send_image(update, context, "talk")
    await send_text_buttons(update, context, load_message("talk"), names)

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
    await send_text_buttons(update, context, load_message("quiz"), topics)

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

async def recommend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gpt_services[update.effective_user.id] = ChatGptService(credentials.chat_gpt_token)

    gpt_services[update.effective_user.id].set_prompt(load_prompt("recommend"))

    chat_states[update.effective_chat.id] = "RECOMMEND"

    await send_image(update, context, "recommend")
    await send_text_buttons(update, context, load_message("recommend"), categories)

async def recommend_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if chat_states.get(update.effective_chat.id) != "RECOMMEND":
        return

    if query.data == "recommend_exit":
        await start(update, context)
        return

    await query.edit_message_reply_markup(reply_markup=None)

    print(f"Recommended buttons: {query.data}")

    if query.data in categories:
        context.chat_data["category"] = query.data

    if query.data == "recommend_dislike":
        context.user_data.setdefault("disliked_items", []).append(query.message.text)
        await gpt_services[update.effective_user.id].add_message(
            f"Мені не сподобалася ця рекомендація. Запропонуй іншу."
        )
    elif query.data == "recommend_like":
        await gpt_services[update.effective_user.id].add_message(
            f"Мені сподобалася ця рекомендація."
        )
    await send_text(update, context, "Який жанр цікавить?")

async def recommend_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    category = context.chat_data["category"]
    genre = update.message.text

    name = recommend_names.get(category)

    text = (
        "✨ Підбираю рекомендації для тебе!\n\n"
        f"📌 Обраний напрям: {name}\n"
        f"🎭 Жанр: {escape(genre)}\n\n"
        "🔎 Шукаю щось цікаве саме для тебе..."
    )

    await send_text(update, context, text)

    print(f"Disliked items: {context.user_data.get("disliked_items")}")
    response = await gpt_services[update.effective_user.id].add_message(
        f"Категорія: {category}. Жанр: {genre}, Список творів, які не сподобалися користувачеві: {context.user_data.get("disliked_items")}"
    )

    await send_text_buttons(update, context, response, {
        "recommend_like": "👍 Подобається",
        "recommend_dislike": "👎 Не подобається",
        "recommend_exit": "🏠 Головне меню"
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
app.add_handler(CommandHandler("recommend", recommend))

app.add_handler(MessageHandler(filters.TEXT, plain_text_handler))

# Зареєструвати обробник колбеку можна так:
# app.add_handler(CallbackQueryHandler(app_button, pattern="^app_.*"))
app.add_handler(CallbackQueryHandler(random_buttons, pattern="^random.*"))
app.add_handler(CallbackQueryHandler(plain_text_handler_talk, pattern="^talk.*"))
app.add_handler(CallbackQueryHandler(quiz_buttons, pattern="^quiz.*"))
app.add_handler(CallbackQueryHandler(recommend_buttons, pattern="^recommend.*"))

app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
