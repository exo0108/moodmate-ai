from datetime import datetime
import json
import os
import random
import sqlite3
from pathlib import Path
from urllib.parse import quote_plus
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from flask import Flask, g, jsonify, redirect, render_template, request, url_for


BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "moodmate.db"

app = Flask(__name__)


EMOTION_KEYWORDS = {
    "焦慮": ["焦慮", "擔心", "害怕", "不安", "緊張"],
    "壓力": ["壓力", "崩潰", "負擔", "喘不過氣"],
    "難過": ["難過", "哭", "失落", "孤單", "痛苦"],
    "開心": ["開心", "快樂", "期待", "喜歡", "幸福"],
    "平靜": ["平靜", "放鬆", "舒服", "安穩"],
    "疲憊": ["疲憊", "沒力", "想睡", "累死", "累", "睡不著", "頭痛"],
}

EMOTION_CONTENT = {
    "焦慮": {
        "advice": "你今天像是背著一些還沒落地的擔心。先不用急著把所有事想清楚，可以從一件最小、最能掌握的事情開始，讓身體知道現在是安全的。",
        "affirmation": "我可以慢慢呼吸，讓不安一點一點鬆開。",
        "music": "Lo-fi、自然音、鋼琴",
        "tone": "#D4A5A5",
        "emoji": "😰",
    },
    "壓力": {
        "advice": "你承受了不少責任，也許身心都正在提醒你需要暫停一下。把任務切小，先完成眼前 10 分鐘能做的部分，就已經很值得肯定。",
        "affirmation": "我不需要一次完成全部，我正在一步一步前進。",
        "music": "白噪音、冥想音樂",
        "tone": "#C4714A",
        "emoji": "😤",
    },
    "難過": {
        "advice": "難過出現時，不代表你不夠堅強，而是你真的在乎。請給自己一些空間感受，也讓溫柔的人事物靠近你一點。",
        "affirmation": "我的感受值得被看見，我也值得被溫柔對待。",
        "music": "療癒抒情、鋼琴",
        "tone": "#8B5A2B",
        "emoji": "😢",
    },
    "開心": {
        "advice": "今天有一些明亮的能量正在你身上流動。記得把這份開心記下來，它會成為之後低潮時可以回望的小光。",
        "affirmation": "我允許自己享受此刻的美好。",
        "music": "City Pop、輕快流行",
        "tone": "#E8956A",
        "emoji": "😊",
    },
    "平靜": {
        "advice": "你的文字裡有一種安穩的節奏。可以延續這份平靜，做一個短短的伸展、喝水，或安靜地陪自己待一會兒。",
        "affirmation": "我允許自己慢慢來，也值得被溫柔對待。",
        "music": "環境音、輕音樂",
        "tone": "#9CAF88",
        "emoji": "😌",
    },
    "疲憊": {
        "advice": "你可能真的累了。今天可以把標準放低一些，先照顧睡眠、飲食和身體的重量，恢復也是很重要的進度。",
        "affirmation": "我可以休息，休息不是停下，而是在照顧自己。",
        "music": "睡眠音樂、慢節奏音樂",
        "tone": "#9E9E8E",
        "emoji": "😴",
    },
}

CONTEXT_KEYWORDS = {
    "romance": {
        "keywords": ["男友", "女友", "吵架", "冷戰", "分手", "已讀", "不回", "喜歡的人"],
        "label": "感情關係",
    },
    "school": {
        "keywords": ["報告", "考試", "作業", "論文", "老師", "上課", "成績"],
        "label": "學業壓力",
    },
    "work": {
        "keywords": ["工作", "上班", "主管", "同事", "開會", "加班"],
        "label": "工作壓力",
    },
    "social": {
        "keywords": ["朋友", "同學", "家人", "尷尬", "被討厭", "社交"],
        "label": "人際壓力",
    },
    "self_doubt": {
        "keywords": ["做不好", "沒用", "失敗", "不夠好", "討厭自己"],
        "label": "自我懷疑",
    },
    "fatigue": {
        "keywords": ["累", "睡不著", "沒力", "疲憊", "頭痛", "想睡"],
        "label": "身心疲憊",
    },
}

EMOTION_OPENINGS = {
    "焦慮": [
        "你現在心裡可能有點亂，像是很多擔心同時擠在一起。",
        "焦慮冒出來的時候，身體會先替你拉警報，這真的不好受。",
        "你會緊繃不是因為你太脆弱，而是這件事對你來說有重量。",
        "我感覺到你正在擔心某些還沒發生、但一直在腦中轉的事。",
        "這份不安很真實，先不要急著把它壓下去。",
    ],
    "壓力": [
        "你今天像是被很多事情推著走，難怪會覺得喘不過氣。",
        "壓力累積到一定程度，連小事都會變得很重。",
        "你可能已經努力撐了一段時間，只是身體和心都需要一點空間。",
        "這不是你抗壓性不夠，而是現在身上真的放了太多東西。",
        "你現在需要的不是再逼自己，而是先把節奏慢一點。",
    ],
    "難過": [
        "你現在的低落是有原因的，不需要假裝沒事。",
        "難過出現時，代表心裡有一塊地方正在求救。",
        "你可能正在消化一件讓自己很受傷或很失望的事。",
        "這份難受不需要立刻被修好，先被看見就已經很重要。",
        "如果今天真的不好過，也請先不要責怪自己。",
    ],
    "開心": [
        "你文字裡有一點亮亮的感覺，像是今天有什麼真的碰到你。",
        "這份開心很值得被記下來，不用急著讓它過去。",
        "我感覺今天的你有一些輕盈的能量。",
        "能感受到喜歡、期待或幸福，本身就是很珍貴的事。",
        "今天有一點美好的東西被你接住了。",
    ],
    "平靜": [
        "你的文字裡有一種慢下來的感覺，像是心終於有地方停靠。",
        "今天的你似乎比較能待在自己身邊，這很不容易。",
        "這份平靜也許不大，但它很真實。",
        "能感覺到安穩，代表你正在和自己重新對齊。",
        "現在的節奏看起來比較柔和，可以好好保留一下。",
    ],
    "疲憊": [
        "你看起來真的累了，不只是身體，也可能是心裡累。",
        "疲憊不是偷懶，它常常是你撐太久之後的訊號。",
        "你可能已經把能量用得差不多了，現在需要先回來照顧自己。",
        "如果今天什麼都不想做，也不代表你做得不好。",
        "你的身體好像正在提醒你，先不要再硬撐了。",
    ],
}

CONTEXT_RESPONSES = {
    "romance": {
        "understanding": [
            "跟在意的人有摩擦，心裡很容易一邊委屈、一邊害怕關係變差。",
            "感情裡的已讀、不回或冷戰，常常會讓人一直猜對方到底在想什麼。",
            "當你在乎一個人時，小小的衝突也可能被放得很大。",
        ],
        "actions": [
            "先不要急著逼自己馬上解決，等情緒穩一點，再寫下你真正想說的三句話。",
            "你可以先把想傳的訊息打在備忘錄裡，隔一段時間再決定要不要送出。",
            "先問自己：我現在最想被理解的是什麼？答案出來後，再考慮怎麼開口。",
        ],
        "affirmations": [
            "我可以在乎一段關係，也可以先照顧好自己的心。",
            "我不需要在情緒最亂的時候立刻做決定。",
            "我的感受值得被好好說出口，也值得被溫柔聽見。",
        ],
    },
    "school": {
        "understanding": [
            "報告、考試或作業壓在眼前時，心裡緊繃是很正常的。",
            "學業壓力常常不是只有事情多，而是擔心自己來不及或做不好。",
            "當期限靠近，大腦很容易一直提醒你還沒完成的部分。",
        ],
        "actions": [
            "現在先抓一個最小步驟，例如整理三個重點，讓自己先有一點掌控感。",
            "先設定 15 分鐘，只處理最容易開始的那一段，不要求一次完成全部。",
            "把要做的事寫成三項，先完成第一項就好，其他先暫時放旁邊。",
        ],
        "affirmations": [
            "我可以先完成一小步，這也是在前進。",
            "我不需要一次準備完全部，先開始就已經很好。",
            "我的價值不等於一次報告或一次考試的結果。",
        ],
    },
    "work": {
        "understanding": [
            "工作、主管或會議帶來的壓力，常常會讓人下班後也很難放鬆。",
            "你可能不是不想做好，而是今天被太多期待和責任拉扯。",
            "加班或工作卡住時，很容易覺得自己一直被追著跑。",
        ],
        "actions": [
            "先列出明天最重要的一件事，其他先從腦袋裡卸下來。",
            "如果可以，給自己十分鐘離開螢幕，讓身體先從工作狀態退一點。",
            "把問題拆成可以問、可以查、可以先做的三類，先從最小的一類開始。",
        ],
        "affirmations": [
            "我可以重視工作，也可以保留自己的界線。",
            "今天的我已經處理了很多，休息不是不負責任。",
            "我不需要用耗盡自己來證明我有價值。",
        ],
    },
    "social": {
        "understanding": [
            "和朋友、同學或家人的互動卡住時，心裡會一直回放那些畫面。",
            "擔心被討厭或覺得尷尬，會讓人很難放過自己。",
            "人際壓力最累的地方，是你可能一直在猜別人怎麼看你。",
        ],
        "actions": [
            "先把那個讓你卡住的畫面寫下來，再問自己：我有沒有可能把它想得太嚴重？",
            "今天先不用急著修復所有關係，先做一件讓自己感到安全的小事。",
            "如果想聯絡對方，可以先用一句簡單、沒有壓力的話開始。",
        ],
        "affirmations": [
            "我可以在乎別人的感受，但不用把所有責任都放在自己身上。",
            "一次尷尬不代表我這個人不好。",
            "我值得被理解，也可以慢慢學著表達自己。",
        ],
    },
    "self_doubt": {
        "understanding": [
            "當你覺得自己什麼都做不好時，那通常是情緒在放大缺點，不是事實的全貌。",
            "自我懷疑會讓人只看見失敗，看不見自己其實已經撐了多久。",
            "你現在可能對自己很失望，但這不代表你真的沒用或不夠好。",
        ],
        "actions": [
            "先不要急著否定自己，今天只要完成一件小事就很棒了。",
            "請寫下一件你最近有做到的小事，哪怕很小也算數。",
            "把「我不夠好」先改成「我現在很挫折」，這會比較接近真相。",
        ],
        "affirmations": [
            "我不是失敗本身，我只是正在經歷一段困難。",
            "我可以不完美，也仍然值得被好好對待。",
            "今天先完成一件小事，就已經是很好的開始。",
        ],
    },
    "fatigue": {
        "understanding": [
            "累、睡不著或沒力，代表身體可能已經撐到需要被照顧了。",
            "身心疲憊時，連平常簡單的事都會變得很費力。",
            "你不是不努力，可能只是能量真的暫時用完了。",
        ],
        "actions": [
            "今天先把標準降低，喝水、洗澡、早點躺下，就是很實際的照顧。",
            "如果睡不著，可以先離開手機五分鐘，只做慢慢呼吸。",
            "先不要排太多事，替自己留一個可以恢復的小空白。",
        ],
        "affirmations": [
            "我可以休息，休息也是生活的一部分。",
            "我不用把自己逼到耗盡，才算有努力。",
            "今天慢一點也可以，我正在照顧自己。",
        ],
    },
}

GENERAL_CONTEXT_RESPONSE = {
    "understanding": [
        "你的文字裡有一些還沒完全說出口的感受，這些感受仍然值得被看見。",
        "即使今天的事情不容易整理，情緒本身已經在提醒你需要多照顧自己一點。",
        "你願意寫下來，代表你已經開始靠近自己的狀態了。",
    ],
    "actions": [
        "先停下來做三次慢呼吸，再決定下一步要做什麼。",
        "可以先寫下一句：我現在最需要的是什麼？不用馬上有標準答案。",
        "今天先做一件能讓身體舒服一點的小事，其他慢慢來。",
    ],
    "affirmations": [
        "我允許自己慢慢來，也值得被溫柔對待。",
        "我的感受有它的理由，我願意先聽聽自己。",
        "今天不用完美，只要真實地陪自己一下。",
    ],
}

MUSIC_TRACKS = {
    "焦慮": [
        ("Weightless", "Marconi Union", "8:09"),
        ("Clair de Lune", "Debussy", "4:52"),
        ("Breathe", "Anna Nalick", "4:14"),
    ],
    "壓力": [
        ("Breathe Me", "Sia", "4:35"),
        ("Meditation White Noise", "MoodMate", "5:00"),
        ("Let It Be", "The Beatles", "3:51"),
    ],
    "難過": [
        ("The Sound of Silence", "Simon & Garfunkel", "3:09"),
        ("那些你很冒險的夢", "林宥嘉", "5:02"),
        ("Someone Like You", "Adele", "4:45"),
    ],
    "開心": [
        ("Golden Hour", "JVKE", "3:24"),
        ("好日子", "告五人", "4:01"),
        ("City Pop Morning", "MoodMate", "3:57"),
    ],
    "平靜": [
        ("River Flows in You", "Yiruma", "3:51"),
        ("流れゆく空", "久石讓", "4:28"),
        ("Nuvole Bianche", "Ludovico Einaudi", "5:56"),
    ],
    "疲憊": [
        ("Lullaby", "Billy Joel", "3:53"),
        ("安靜", "周杰倫", "5:19"),
        ("Slow Sleep Waves", "MoodMate", "6:10"),
    ],
}

SPOTIFY_SEARCH_BASE = "https://open.spotify.com/search/"
SPOTIFY_PLAYLIST_EMBEDS = {
    "focus": {
        "title": "Deep Focus",
        "description": "適合任務、報告、讀書與需要降低干擾的時候。",
        "url": "https://open.spotify.com/embed/playlist/37i9dQZF1DWZeKCadgRdKQ?utm_source=generator&theme=0",
    },
    "piano": {
        "title": "Peaceful Piano",
        "description": "適合平靜、難過、想被溫柔接住的時候。",
        "url": "https://open.spotify.com/embed/playlist/37i9dQZF1DX4sWSpwq3LiO?utm_source=generator&theme=0",
    },
    "lofi": {
        "title": "lofi beats",
        "description": "適合焦慮、不安，或想要柔和背景節奏的時候。",
        "url": "https://open.spotify.com/embed/playlist/37i9dQZF1DWWQRwui0ExPn?utm_source=generator&theme=0",
    },
    "happy": {
        "title": "Happy Hits!",
        "description": "適合開心、期待，想延續明亮能量的時候。",
        "url": "https://open.spotify.com/embed/playlist/37i9dQZF1DXdPec7aLTmlC?utm_source=generator&theme=0",
    },
    "sleep": {
        "title": "Classical Sleep",
        "description": "適合疲憊、想睡、需要慢慢降速的時候。",
        "url": "https://open.spotify.com/embed/playlist/37i9dQZF1DX8Sz1gsYZdwj?utm_source=generator&theme=0",
    },
}


def spotify_search_url(title, artist=""):
    return SPOTIFY_SEARCH_BASE + quote_plus(f"{title} {artist}".strip())


def recommend_spotify_tracks(entry):
    emotion = entry["emotion"]
    content = entry["content"]
    tracks = MUSIC_TRACKS.get(emotion, MUSIC_TRACKS["平靜"])

    if any(keyword in content for keyword in ["睡", "失眠", "累", "疲憊", "沒力"]):
        tracks = [
            ("Weightless", "Marconi Union", "8:09"),
            ("Nuvole Bianche", "Ludovico Einaudi", "5:56"),
            ("Lullaby", "Billy Joel", "3:53"),
        ]
        reason = "文字裡有疲累或睡眠訊號，適合低刺激、慢節奏的聲音。"
    elif any(keyword in content for keyword in ["報告", "作業", "截止", "忙", "壓力"]):
        tracks = [
            ("Deep Focus", "Spotify", "3:00"),
            ("Meditation White Noise", "MoodMate", "5:00"),
            ("River Flows in You", "Yiruma", "3:51"),
        ]
        reason = "你提到任務或壓力，推薦能穩住注意力、降低干擾的音樂。"
    elif any(keyword in content for keyword in ["哭", "孤單", "失落", "痛苦", "難過"]):
        tracks = [
            ("The Sound of Silence", "Simon & Garfunkel", "3:09"),
            ("Someone Like You", "Adele", "4:45"),
            ("那些你很冒險的夢", "林宥嘉", "5:02"),
        ]
        reason = "文字裡有低落感，適合讓情緒被接住的抒情與鋼琴。"
    else:
        reason = f"AI 依據今日主要情緒「{emotion}」與日記語氣，挑選適合此刻的 Spotify 搜尋歌單。"

    return [
        {
            "title": title,
            "artist": artist,
            "duration": duration,
            "url": spotify_search_url(title, artist),
            "reason": reason if index == 0 else "同一情緒氛圍的延伸推薦。",
        }
        for index, (title, artist, duration) in enumerate(tracks)
    ]


def recommend_spotify_embed(entry):
    content = entry["content"]
    emotion = entry["emotion"]

    if any(keyword in content for keyword in ["報告", "作業", "截止", "忙", "壓力"]):
        embed = SPOTIFY_PLAYLIST_EMBEDS["focus"]
        reason = "你提到任務或壓力，所以直接嵌入 Deep Focus，讓音樂在頁面內就能穩住注意力。"
    elif any(keyword in content for keyword in ["睡", "失眠", "累", "疲憊", "沒力", "想睡"]):
        embed = SPOTIFY_PLAYLIST_EMBEDS["sleep"]
        reason = "你提到疲憊或睡眠訊號，所以嵌入慢速、低刺激的睡眠歌單。"
    elif emotion in ["難過", "平靜"]:
        embed = SPOTIFY_PLAYLIST_EMBEDS["piano"]
        reason = f"今日主要情緒是「{emotion}」，適合用鋼琴與留白讓情緒慢慢沉澱。"
    elif emotion == "開心":
        embed = SPOTIFY_PLAYLIST_EMBEDS["happy"]
        reason = "今天有明亮能量，嵌入輕快歌單延續這份好心情。"
    elif emotion == "焦慮":
        embed = SPOTIFY_PLAYLIST_EMBEDS["lofi"]
        reason = "焦慮時適合柔和、穩定、低干擾的節奏，所以嵌入 lofi beats。"
    else:
        embed = SPOTIFY_PLAYLIST_EMBEDS["piano"]
        reason = "AI 選擇一組安全、低刺激、適合正念陪伴的 Spotify 歌單。"

    return {**embed, "reason": reason}


def emotion_meta(emotion):
    return EMOTION_CONTENT.get(emotion, EMOTION_CONTENT["平靜"])


def detect_contexts(content):
    matches = []
    for key, context in CONTEXT_KEYWORDS.items():
        count = sum(1 for keyword in context["keywords"] if keyword in content)
        if count:
            matches.append({**context, "key": key, "count": count})
    matches.sort(key=lambda item: item["count"], reverse=True)
    return matches


def generate_ai_reflection(content, emotion, score):
    contexts = detect_contexts(content)
    primary_context = contexts[0] if contexts else None
    context_templates = (
        CONTEXT_RESPONSES[primary_context["key"]]
        if primary_context
        else GENERAL_CONTEXT_RESPONSE
    )
    emotion_templates = EMOTION_OPENINGS.get(emotion, EMOTION_OPENINGS["平靜"])

    emotional_hold = random.choice(emotion_templates)
    situation_understanding = random.choice(context_templates["understanding"])
    small_action = random.choice(context_templates["actions"])

    return "\n\n".join([emotional_hold, situation_understanding, small_action])


def generate_affirmation(content, emotion, score):
    contexts = detect_contexts(content)
    if contexts:
        templates = CONTEXT_RESPONSES[contexts[0]["key"]]["affirmations"]
    else:
        templates = GENERAL_CONTEXT_RESPONSE["affirmations"]
    return random.choice(templates)


def call_openrouter_feedback(content, selected_emotion, detected_emotion, score):
    api_key = os.getenv("OPENROUTER_API_KEY")
    model = os.getenv("OPENROUTER_MODEL")
    if not api_key or not model:
        return None

    contexts = detect_contexts(content)
    context_labels = [context["label"] for context in contexts] or ["未明確分類"]
    prompt = f"""
你是 MoodMate AI，一個溫柔但不制式的情緒陪伴網站。
請根據使用者的日記內容產生個人化回饋，不要只依情緒標籤。

使用者日記：
{content}

使用者選擇的情緒標籤：{selected_emotion or "未選擇"}
系統文字判斷的主要情緒：{detected_emotion}
情緒分數：{score}
偵測到的情境分類：{"、".join(context_labels)}

請輸出繁體中文 JSON，不要 markdown，不要多餘說明。
格式：
{{
  "advice_paragraphs": [
    "先接住情緒，1 到 2 句，不要太像諮商報告",
    "理解目前情境，必須明確回應日記裡的具體事件",
    "給一個今天能做的小行動建議"
  ],
  "affirmation": "一句短短的療癒話語，需貼近日記情境"
}}

限制：
- 每段不超過 55 字
- 不要說你是 AI
- 不要診斷
- 不要過度正向
- 不要重複使用同一句開頭
""".strip()

    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "你只輸出有效 JSON。你的語氣自然、溫柔、具體，會讀懂日記中的事件。",
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.85,
        "max_tokens": 450,
    }
    request = Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://127.0.0.1:5000",
            "X-Title": "MoodMate AI",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode("utf-8"))
        content_text = data["choices"][0]["message"]["content"].strip()
        parsed = json.loads(content_text)
        paragraphs = parsed.get("advice_paragraphs", [])
        affirmation = parsed.get("affirmation", "")
        if len(paragraphs) != 3 or not affirmation:
            return None
        return {
            "advice": "\n\n".join(paragraph.strip() for paragraph in paragraphs),
            "affirmation": affirmation.strip(),
        }
    except (HTTPError, URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
        return None


def call_gemini_feedback(content, selected_emotion, detected_emotion, score):
    api_key = os.getenv("GEMINI_API_KEY")
    model = os.getenv("GEMINI_MODEL", "gemini-flash-lite-latest")
    if not api_key:
        return None

    contexts = detect_contexts(content)
    context_labels = [context["label"] for context in contexts] or ["未明確分類"]
    prompt = f"""
你是 MoodMate AI，一個溫柔、自然、不制式的情緒陪伴網站。
你必須真正讀取使用者日記內容，不能只根據情緒標籤回答。

使用者日記：
{content}

使用者選擇的情緒標籤：{selected_emotion or "未選擇"}
系統文字判斷的主要情緒：{detected_emotion}
情緒分數：{score}
偵測到的情境分類：{"、".join(context_labels)}

請輸出繁體中文 JSON，不要 markdown，不要多餘說明。
格式：
{{
  "advice_paragraphs": [
    "先接住情緒，1 到 2 句，語氣自然",
    "理解目前情境，必須明確回應日記裡的具體事件",
    "給一個今天能做的小行動建議"
  ],
  "affirmation": "一句短短的療癒話語，需貼近日記情境"
}}

限制：
- 每段不超過 55 字
- 不要說你是 AI
- 不要診斷
- 不要像心理諮商報告
- 不要過度正向
- 不要固定開頭
""".strip()

    payload = {
        "systemInstruction": {
            "parts": [
                {
                    "text": "你只輸出有效 JSON。語氣像一位溫柔朋友，具體回應日記事件。"
                }
            ]
        },
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.9,
            "maxOutputTokens": 500,
            "responseMimeType": "application/json",
        },
    }
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode("utf-8"))
        content_text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
        parsed = json.loads(content_text)
        paragraphs = parsed.get("advice_paragraphs", [])
        affirmation = parsed.get("affirmation", "")
        if len(paragraphs) != 3 or not affirmation:
            return None
        return {
            "advice": "\n\n".join(paragraph.strip() for paragraph in paragraphs),
            "affirmation": affirmation.strip(),
        }
    except (HTTPError, URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError):
        return None


def build_feedback(content, selected_emotion, detected_emotion, score):
    gemini_feedback = call_gemini_feedback(content, selected_emotion, detected_emotion, score)
    if gemini_feedback:
        return gemini_feedback

    api_feedback = call_openrouter_feedback(content, selected_emotion, detected_emotion, score)
    if api_feedback:
        return api_feedback
    return {
        "advice": generate_ai_reflection(content, detected_emotion, score),
        "affirmation": generate_affirmation(content, detected_emotion, score),
    }


def entry_preview(entry, length=22):
    content = entry["content"]
    return content if len(content) <= length else content[:length] + "..."


def emotion_stats(rows):
    counts = {}
    for row in rows:
        counts[row["emotion"]] = counts.get(row["emotion"], 0) + 1

    if not counts:
        return [
            {"label": "平靜", "value": 40, "color": emotion_meta("平靜")["tone"]},
            {"label": "開心", "value": 25, "color": emotion_meta("開心")["tone"]},
            {"label": "壓力", "value": 20, "color": emotion_meta("壓力")["tone"]},
            {"label": "疲憊", "value": 15, "color": emotion_meta("疲憊")["tone"]},
        ]

    total = sum(counts.values())
    return [
        {
            "label": emotion,
            "value": round(count / total * 100),
            "color": emotion_meta(emotion)["tone"],
        }
        for emotion, count in sorted(counts.items(), key=lambda item: item[1], reverse=True)
    ][:4]


def parse_created_at(value):
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return datetime.now()


def dashboard_context(entries):
    now = datetime.now()
    total_entries = len(entries)
    average_score = round(sum(entry["score"] for entry in entries) / total_entries) if entries else 67
    unique_days = sorted({entry["created_at"][:10] for entry in entries})
    consecutive_days = min(len(unique_days), 7) if unique_days else 7

    emotion_counts = {}
    for entry in entries:
        emotion_counts[entry["emotion"]] = emotion_counts.get(entry["emotion"], 0) + 1

    if entries:
        total = sum(emotion_counts.values())
        distribution = [
            {
                "label": emotion,
                "value": round(count / total * 100),
                "color": emotion_meta(emotion)["tone"],
            }
            for emotion, count in sorted(emotion_counts.items(), key=lambda item: item[1], reverse=True)
        ]
    else:
        distribution = [
            {"label": "平靜", "value": 32, "color": emotion_meta("平靜")["tone"]},
            {"label": "開心", "value": 24, "color": emotion_meta("開心")["tone"]},
            {"label": "壓力", "value": 18, "color": emotion_meta("壓力")["tone"]},
            {"label": "疲憊", "value": 14, "color": emotion_meta("疲憊")["tone"]},
            {"label": "焦慮", "value": 8, "color": emotion_meta("焦慮")["tone"]},
            {"label": "難過", "value": 4, "color": emotion_meta("難過")["tone"]},
        ]

    stats_cards = [
        {"icon": "📔", "value": total_entries or 18, "unit": "篇", "label": "本月日記", "color": "#C4714A", "bg": "rgba(196, 113, 74, 0.08)"},
        {"icon": "🌬️", "value": 12, "unit": "次", "label": "呼吸練習", "color": "#9CAF88", "bg": "rgba(156, 175, 136, 0.10)"},
        {"icon": "💫", "value": average_score, "unit": "/100", "label": "平均情緒分", "color": "#D4A5A5", "bg": "rgba(212, 165, 165, 0.10)"},
        {"icon": "🔥", "value": consecutive_days, "unit": "天", "label": "連續天數", "color": "#E8956A", "bg": "rgba(232, 149, 106, 0.08)"},
    ]

    entries_by_day = {}
    for entry in entries:
        created = parse_created_at(entry["created_at"])
        if created.year == now.year and created.month == now.month:
            day = created.day
            entries_by_day.setdefault(day, entry)

    first_day = datetime(now.year, now.month, 1)
    first_weekday = (first_day.weekday() + 1) % 7
    if now.month == 12:
        next_month = datetime(now.year + 1, 1, 1)
    else:
        next_month = datetime(now.year, now.month + 1, 1)
    days_in_month = (next_month - first_day).days

    calendar_days = []
    for _ in range(first_weekday):
        calendar_days.append(None)
    for day in range(1, days_in_month + 1):
        entry = entries_by_day.get(day)
        meta = emotion_meta(entry["emotion"]) if entry else None
        calendar_days.append(
            {
                "day": day,
                "is_today": day == now.day,
                "emoji": meta["emoji"] if meta else "",
                "color": meta["tone"] if meta else "#E8D5B7",
            }
        )

    return {
        "month_label": f"{now.year} 年 {now.month} 月",
        "calendar_title": f"{now.month} 月情緒月曆",
        "stats_cards": stats_cards,
        "average_score": average_score,
        "distribution": distribution,
        "calendar_days": calendar_days,
    }


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    DATABASE.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS diary_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            emotion TEXT NOT NULL,
            score INTEGER NOT NULL,
            advice TEXT NOT NULL,
            affirmation TEXT NOT NULL,
            music_type TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    db.commit()
    db.close()


def analyze_emotion(content, selected_emotion=None):
    text = content or ""
    matched_emotion = None
    matched_count = 0

    for emotion, keywords in EMOTION_KEYWORDS.items():
        count = sum(1 for keyword in keywords if keyword in text)
        if count > matched_count:
            matched_emotion = emotion
            matched_count = count

    emotion = matched_emotion or selected_emotion or "平靜"
    if emotion not in EMOTION_CONTENT:
        emotion = "平靜"

    base_score = {
        "焦慮": (72, 91),
        "壓力": (74, 94),
        "難過": (68, 90),
        "開心": (76, 95),
        "平靜": (60, 84),
        "疲憊": (66, 88),
    }[emotion]
    score = random.randint(*base_score)
    result = EMOTION_CONTENT[emotion]
    feedback = build_feedback(content, selected_emotion, emotion, score)

    return {
        "emotion": emotion,
        "score": score,
        "advice": feedback["advice"],
        "affirmation": feedback["affirmation"],
        "music_type": result["music"],
        "tone": result["tone"],
    }


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/diary")
def diary():
    db = get_db()
    recent_entries = db.execute(
        "SELECT * FROM diary_entries ORDER BY created_at DESC LIMIT 8"
    ).fetchall()
    total_entries = db.execute("SELECT COUNT(*) AS count FROM diary_entries").fetchone()["count"]
    weekly_rows = db.execute(
        "SELECT emotion FROM diary_entries ORDER BY created_at DESC LIMIT 7"
    ).fetchall()
    return render_template(
        "diary.html",
        emotions=list(EMOTION_KEYWORDS.keys()),
        recent_entries=recent_entries,
        mood_stats=emotion_stats(weekly_rows),
        emotion_meta=emotion_meta,
        entry_preview=entry_preview,
        total_entries=total_entries,
        today=datetime.now(),
    )


@app.route("/diary/new", methods=["GET", "POST"])
def diary_new():
    if request.method == "POST":
        content = request.form.get("content", "").strip()
        selected_emotion = request.form.get("emotion", "").strip()
        if not content:
            content = "今天我想先安靜陪自己一下。"

        analysis = analyze_emotion(content, selected_emotion)
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        db = get_db()
        cursor = db.execute(
            """
            INSERT INTO diary_entries
            (content, emotion, score, advice, affirmation, music_type, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                content,
                analysis["emotion"],
                analysis["score"],
                analysis["advice"],
                analysis["affirmation"],
                analysis["music_type"],
                created_at,
            ),
        )
        db.commit()
        return redirect(url_for("result", entry_id=cursor.lastrowid))

    return render_template(
        "diary_compose.html",
        emotions=list(EMOTION_KEYWORDS.keys()),
        today=datetime.now(),
    )


@app.route("/analysis")
def analysis():
    latest = get_db().execute(
        "SELECT id FROM diary_entries ORDER BY created_at DESC LIMIT 1"
    ).fetchone()
    if latest is None:
        return redirect(url_for("diary"))
    return redirect(url_for("result", entry_id=latest["id"]))


@app.route("/result/<int:entry_id>")
def result(entry_id):
    entry = get_db().execute(
        "SELECT * FROM diary_entries WHERE id = ?", (entry_id,)
    ).fetchone()
    if entry is None:
        return redirect(url_for("diary"))

    meta = emotion_meta(entry["emotion"])
    return render_template(
        "result.html",
        entry=entry,
        tone=meta["tone"],
        emoji=meta["emoji"],
        advice_paragraphs=entry["advice"].split("\n\n"),
        tracks=recommend_spotify_tracks(entry),
        spotify_mood_url=spotify_search_url(entry["music_type"]),
        spotify_embed=recommend_spotify_embed(entry),
    )


@app.route("/breathing")
def breathing():
    quotes = [
        "每一次呼吸，都是回到自己的路。",
        "今天只需要先照顧好這一刻。",
        "慢慢來，你已經在路上了。",
    ]
    return render_template("breathing.html", quote=random.choice(quotes))


@app.route("/dashboard")
def dashboard():
    entries = get_db().execute(
        "SELECT * FROM diary_entries ORDER BY created_at DESC"
    ).fetchall()
    return render_template(
        "dashboard.html",
        entries=entries,
        dashboard=dashboard_context(entries),
        emotion_meta=emotion_meta,
        entry_preview=entry_preview,
        parse_created_at=parse_created_at,
    )


@app.route("/api/dashboard-data")
def dashboard_data():
    rows = get_db().execute(
        """
        SELECT emotion, score, created_at
        FROM diary_entries
        ORDER BY created_at ASC
        """
    ).fetchall()

    by_date = {}
    for row in rows:
        key = row["created_at"][:10]
        by_date.setdefault(key, []).append(row["score"])

    if len(by_date) >= 2:
        recent_dates = sorted(by_date.keys())[-7:]
        weekday_labels = ["週一", "週二", "週三", "週四", "週五", "週六", "週日"]
        line_labels = [
            weekday_labels[parse_created_at(date + " 00:00:00").weekday()]
            for date in recent_dates
        ]
        line_scores = [round(sum(by_date[date]) / len(by_date[date])) for date in recent_dates]
    else:
        line_labels = ["週一", "週二", "週三", "週四", "週五", "週六", "週日"]
        line_scores = [62, 45, 55, 72, 80, 88, 68]

    emotion_counts = {}

    for row in rows:
        emotion_counts[row["emotion"]] = emotion_counts.get(row["emotion"], 0) + 1

    if not rows:
        emotion_counts = {"平靜": 32, "開心": 24, "壓力": 18, "疲憊": 14, "焦慮": 8, "難過": 4}

    pie_labels = list(emotion_counts.keys())

    return jsonify(
        {
            "line": {"labels": line_labels, "scores": line_scores},
            "pie": {
                "labels": pie_labels,
                "counts": list(emotion_counts.values()),
                "colors": [emotion_meta(label)["tone"] for label in pie_labels],
            },
        }
    )


@app.context_processor
def inject_globals():
    return {
        "nav_items": [
            ("home", "首頁", "index"),
            ("notebook", "我的筆記本", "diary"),
            ("breath", "正念呼吸", "breathing"),
            ("chart", "情緒紀錄", "dashboard"),
        ],
        "json": json,
    }


init_db()


if __name__ == "__main__":
    app.run(debug=True, use_reloader=False)
