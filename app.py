import json
import os
from datetime import datetime

import requests
from flask import Flask, jsonify, render_template, request

from data import CITIES, PRAYER_INFO, RECITERS, SURAHS, ZIKR_STEPS

app = Flask(__name__)

METHOD = 13
QUESTIONS_FILE = os.path.join(os.path.dirname(__file__), 'questions.json')

def load_questions():
    with open(QUESTIONS_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)

QUESTIONS = load_questions()

# РУЧНАЯ ТРАНСКРИПЦИЯ ДЛЯ ПОПУЛЯРНЫХ СУР (Правильная)
MANUAL_TRANSLIT = {
    "1:1": "Бисмилляхир-Рахманир-Рахим",
    "1:2": "Альхамду лилляхи Раббиль-алямин",
    "1:3": "Ар-Рахманир-Рахим",
    "1:4": "Малики Явмид-Дин",
    "1:5": "Иййяка на'буду ва иййяка наста'ин",
    "1:6": "Ихдинас-сыраталь-мустакым",
    "1:7": "Сыратал-лязина ан'амта алейхим, гайриль-магдуби алейхим ва ляд-даллин",
    
    "112:1": "Куль хуваллаху ахад",
    "112:2": "Аллахус-Самад",
    "112:3": "Лям йалид ва лям йуляд",
    "112:4": "Ва лям йакул ляху куфуван ахад",
    
    "113:1": "Куль а'узу би Раббиль-фаляк",
    "113:2": "Мин шарри ма халяк",
    "113:3": "Ва мин шарри гасикын иза вакаб",
    "113:4": "Ва мин шаррин-наффасати филь-укад",
    "113:5": "Ва мин шарри хасидин иза хасад",
    
    "114:1": "Куль а'узу би Раббин-нас",
    "114:2": "Маликин-нас",
    "114:3": "Иляхир-нас",
    "114:4": "Мин шарриль-васвасиль-ханнас",
    "114:5": "Аллязи йувасвису фи судурин-нас",
    "114:6": "Миналь-джиннати ван-нас"
}

def get_prayer_times(city_name):
    city_info = CITIES[city_name]
    today = datetime.now().strftime("%d-%m-%Y")
    
    url = (
        f"https://api.aladhan.com/v1/timings/{today}"
        f"?latitude={city_info['lat']}&longitude={city_info['lon']}"
        f"&method={METHOD}&timezonestring={city_info['tz']}"
    )
    
    response = requests.get(url).json()
    timings = response["data"]["timings"]
    
    return {
        "Фаджр": {
            "start": timings["Fajr"],
            "end": timings["Sunrise"]
        },
        "Зухр": timings["Dhuhr"],
        "Аср": timings["Asr"],
        "Магриб": timings["Maghrib"],
        "Иша": timings["Isha"],
    }

@app.route('/')
def index():
    city = request.args.get('city', 'Москва')
    if city not in CITIES:
        city = 'Москва'
        
    times = get_prayer_times(city)
    
    return render_template(
        'index.html',
        times=times,
        cities=list(CITIES.keys()),
        current_city=city,
        surahs=SURAHS,
        reciters=list(RECITERS.keys()),
        prayer_info=PRAYER_INFO,
        zikr_steps=ZIKR_STEPS,
        questions=QUESTIONS
    )

@app.route('/audio/<int:surah_num>')
def audio(surah_num):
    reciter = request.args.get('reciter', 'Мухаммад Аль Лухайдан')
    base_url = RECITERS.get(reciter, RECITERS["Мухаммад Аль Лухайдан"])
    url = f"{base_url}{surah_num:03d}.mp3"
    return {"url": url}

@app.route('/surah/<int:surah_num>')
def surah_text(surah_num):
    # Запрашиваем арабский, русский перевод и английскую транскрипцию
    url = f"https://api.alquran.cloud/v1/surah/{surah_num}/editions/quran-uthmani,ru.kuliev,en.transliteration"
    response = requests.get(url).json()
    
    if response.get("code") != 200:
        return jsonify({"error": "Не удалось загрузить суру"}), 500
    
    editions = response["data"]
    arabic_edition = next((e for e in editions if e["edition"]["identifier"] == "quran-uthmani"), None)
    russian_edition = next((e for e in editions if e["edition"]["identifier"] == "ru.kuliev"), None)
    translit_edition = next((e for e in editions if e["edition"]["identifier"] == "en.transliteration"), None)
    
    if not arabic_edition or not russian_edition:
        return jsonify({"error": "Не удалось получить текст"}), 500
    
    ayahs = []
    for i, ayah in enumerate(arabic_edition["ayahs"]):
        arabic_text = ayah["text"]
        russian_text = russian_edition["ayahs"][i]["text"] if i < len(russian_edition["ayahs"]) else ""
        
        # Сначала проверяем, есть ли ручная правильная транскрипция для этого аята
        translit_key = f"{surah_num}:{ayah['numberInSurah']}"
        transliteration = MANUAL_TRANSLIT.get(translit_key, "")
        
        # Если ручной нет, берем английскую (латиницу)
        if not transliteration and translit_edition and i < len(translit_edition["ayahs"]):
            transliteration = translit_edition["ayahs"][i]["text"]

        ayahs.append({
            "number": ayah["numberInSurah"],
            "arabic": arabic_text,
            "russian": russian_text,
            "transliteration": transliteration
        })
    
    return jsonify({
        "name": arabic_edition["name"],
        "englishName": arabic_edition["englishName"],
        "ayahs": ayahs
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)