import telebot
import requests
import jsons
import argparse
import sys
from Class_ModelResponse import ModelResponse

parser = argparse.ArgumentParser(description='Telegram Bot LM Studio Client')
parser.add_argument('--token', type=str, help='Ваш токен Telegram бота', required=True)
args = parser.parse_args()

#Получаем токен из аргументов командной строки
API_TOKEN = args.token

try:
    bot = telebot.TeleBot(API_TOKEN)
except Exception as e:
    print(f"Ошибка при инициализации бота. Проверьте токен. \nДетали: {e}")
    sys.exit(1)

# Словарь для хранения истории диалогов
user_histories = {}

# Команды
@bot.message_handler(commands=['start'])
def send_welcome(message):
    welcome_text = (
        "Привет! Я ваш Telegram бот с памятью контекста.\n"
        "Доступные команды:\n"
        "/start - вывод всех доступных команд\n"
        "/model - выводит название используемой языковой модели\n"
        "/clear - очистить историю диалога (сбросить контекст)\n"
        "Отправьте любое сообщение, и я отвечу с помощью LLM модели, учитывая наш диалог."
    )
    bot.reply_to(message, welcome_text)

@bot.message_handler(commands=['model'])
def send_model_name(message):
    try:
        response = requests.get('http://localhost:1234/v1/models')
        if response.status_code == 200:
            model_info = response.json()
            if 'data' in model_info and len(model_info['data']) > 0:
                model_name = model_info['data'][0]['id']
                bot.reply_to(message, f"Используемая модель: {model_name}")
            else:
                bot.reply_to(message, "Список моделей пуст или имеет неверный формат.")
        else:
            bot.reply_to(message, 'Не удалось получить информацию о модели.')
    except Exception as e:
        bot.reply_to(message, f'Ошибка соединения с LM Studio: {e}')

@bot.message_handler(commands=['clear'])
def handle_clear_history(message):
    user_id = message.from_user.id
    user_histories[user_id] = []
    bot.reply_to(message, "История диалога очищена. Я забыл всё, о чем мы говорили ранее.")

@bot.message_handler(func=lambda message: True)
def handle_message(message):
    user_id = message.from_user.id
    user_query = message.text

    if user_id not in user_histories:
        user_histories[user_id] = []

    user_histories[user_id].append({
        "role": "user",
        "content": user_query
    })

    request = {
        "messages": user_histories[user_id]
    }

    try:
        response = requests.post(
            'http://localhost:1234/v1/chat/completions',
            json=request
        )

        if response.status_code == 200:
            model_response: ModelResponse = jsons.loads(response.text, ModelResponse)
            assistant_answer = model_response.choices[0].message.content
            
            user_histories[user_id].append({
                "role": "assistant",
                "content": assistant_answer
            })
            
            bot.reply_to(message, assistant_answer)
        else:
            bot.reply_to(message, f'Произошла ошибка при обращении к модели. Код: {response.status_code}')
            if user_histories[user_id]:
                user_histories[user_id].pop()
            
    except Exception as e:
        bot.reply_to(message, f'Произошла ошибка: {e}')
        if user_id in user_histories and user_histories[user_id]:
             user_histories[user_id].pop()

if __name__ == '__main__':
    print("Бот запущен...")
    bot.polling(none_stop=True)