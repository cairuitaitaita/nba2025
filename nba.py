import streamlit as st
import requests, time, os, json, pandas as pd
import datetime

# ==================== DEMO 数据 ====================
DEMO_GAMES = [
    {"gameId": "20251130_001", "homeTeam": {"teamName": "勇士", "score": 118, "statistics": {"threePointersAttempted": 29, "threePointersMade": 9}, "players": [{"nameZh": "库里", "points": 39, "rebounds": 5, "minutes": 32}]}, 
     "awayTeam": {"teamName": "灰熊", "score": 96, "statistics": {"threePointersAttempted": 19, "threePointersMade": 6}, "players": []}, "period": 4, "gameClock": "5:12.0"},
    {"gameId": "20251201_002", "homeTeam": {"teamName": "湖人", "score": 112, "statistics": {"threePointersAttempted": 25, "threePointersMade": 8}, "players": [{"nameZh": "詹姆斯", "points": 37, "rebounds": 8, "minutes": 30}]}, 
     "awayTeam": {"teamName": "爵士", "score": 89, "statistics": {"threePointersAttempted": 21, "threePointersMade": 7}, "players": []}, "period": 4, "gameClock": "4:33.0"},
    {"gameId": "20251202_003", "homeTeam": {"teamName": "掘金", "score": 120, "statistics": {"threePointersAttempted": 27, "threePointersMade": 9}, "players": [{"nameZh": "约基奇", "points": 32, "rebounds": 18, "minutes": 28}]}, 
     "awayTeam": {"teamName": "骑士", "score": 101, "statistics": {"threePointersAttempted": 22, "threePointersMade": 8}, "players": []}, "period": 4, "gameClock": "3:55.0"}
]

NAME_MAP = {
    "Stephen Curry": "库里", "LeBron James": "詹姆斯", "Luka Dončić": "东契奇", "Nikola Jokić": "约基奇",
    "Kevin Durant": "杜兰特", "Austin Reaves": "里夫斯", "Jayson Tatum": "塔图姆", "Jalen Brunson": "布伦森",
    "Anthony Edwards": "爱德华兹", "Pascal Siakam": "西亚卡姆", "Chris Paul": "保罗", "Domantas Sabonis": "萨博尼斯",
    "Joel Embiid": "恩比德", "Giannis Antetokounmpo": "字母哥", "Ja Morant": "莫兰特", "Trae Young": "特雷·杨",
    "Donovan Mitchell": "米切尔", "De'Aaron Fox": "福克斯", "Julius Randle": "兰德尔", "Tyrese Maxey": "马克西",
    "Jimmy Butler": "巴特勒", "Zion Williamson": "锡安", "Jalen Green": "杰伦·格林", "Anthony Davis": "浓眉",
    "Karl-Anthony Towns": "唐斯", "Devin Booker": "布克", "Tyrese Haliburton": "哈利伯顿", "Shai Gilgeous-Alexander": "亚历山大"
}

with open("config.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

if "seen" not in st.session_state:
    st.session_state.seen = set()

def log_alert(alert_type, match, detail):
    now = datetime.datetime.now().strftime("%m-%d %H:%M")
    new_row = pd.DataFrame([{"时间": now, "类型": alert_type, "比赛": match, "详情": detail}])
    try:
        if os.path.exists("历史警报记录.xlsx"):
            df = pd.read_excel("历史警报记录.xlsx")
            df = pd.concat([df, new_row], ignore_index=True)
        else:
            df = new_row
        df.to_excel("历史警报记录.xlsx", index=False)
    except:
        pass

# ==================== 微信推送（Server酱）====================
def send_wechat(title, content):
    try:
        sendkey = cfg.get("wechat_sendkey", "")
        if not sendkey: return
        url = f"https://sctapi.ftqq.com/{sendkey}.send"
        requests.post(url, data={"title": title, "desp": content}, timeout=5)
    except:
        pass

@st.cache_data(ttl=3)
def get_live_games():
    try:
        r = requests.get("https://cdn.nba.com/static/json/liveData/scoreboard/todaysScoreboard.json", timeout=8)
        return r.json()["scoreboard"]["games"]
    except:
        return []

def get_boxscore(game_id):
    try:
        r = requests.get(f"https://cdn.nba.com/static/json/liveData/boxscore/boxscore_{game_id}.json", timeout=8)
        return r.json()["game"]
    except:
        return None

st.set_page_config(layout="wide", page_title="NBA终极吃肉机2025")
st.markdown("<h1 style='color:#ff0066;text-align:center'>NBA终极吃肉机 2025</h1>", unsafe_allow_html=True)
st.markdown("<h3 style='color:#00ff00;text-align:center'>第4节皇冠狙击 · 实时数据 · 一键吃肉</h3>", unsafe_allow_html=True)

games = get_live_games()
display_games = []

if games:
    for g in games:
        if g["gameStatus"] != 3 or g["period"] != 4: continue
        box = get_boxscore(g["gameId"])
        if not box: continue
        mins_left = int(g["gameClock"].split(":")[0])
        if mins_left > cfg["max_minutes_left"]: continue

        watch_players = []
        for team in [box["homeTeam"], box["awayTeam"]]:
            for p in team.get("players", []):
                if p.get("status") != "ACTIVE": continue
                en = f"{p['firstName']} {p['familyName']}"
                zh = NAME_MAP.get(en)
                if zh and zh in cfg["watch_players"]:
                    minutes = int(p["minutes"].split(":")[0]) if p.get("minutes") and ":" in p["minutes"] else 0
                    watch_players.append({"nameZh": zh, "points": p["points"], "rebounds": p["rebounds"], "minutes": minutes})

        display_games.append({
            "gameId": g["gameId"],
            "homeTeam": {"teamName": box["homeTeam"]["teamName"], "score": box["homeTeam"]["score"], "statistics": box["homeTeam"]["statistics"]},
            "awayTeam": {"teamName": box["awayTeam"]["teamName"], "score": box["awayTeam"]["score"], "statistics": box["awayTeam"]["statistics"]},
            "period": 4, "gameClock": g["gameClock"] + ".0", "watch_players": watch_players
        })
else:
    if cfg.get("show_demo", True):
        display_games = DEMO_GAMES
        st.info("暂无第4节比赛，显示 demo 数据（真实比赛北京时间早上7点后出现）")
    else:
        st.warning("暂无比赛")
        display_games = []

for game in display_games:
    try:
        home_name = game["homeTeam"]["teamName"]
        away_name = game["awayTeam"]["teamName"]
        h_score = int(game["homeTeam"]["score"])
        a_score = int(game["awayTeam"]["score"])
        clock = game["gameClock"].split(".")[0]
        mins = int(clock.split(":")[0])
        gid = str(game["gameId"])
        score_str = f"{away_name} {a_score} - {h_score} {home_name}"
        st.markdown(f"### {score_str}  Q4 {clock}")

        t3a = game["homeTeam"]["statistics"].get("threePointersAttempted",0) + game["awayTeam"]["statistics"].get("threePointersAttempted",0)
        t3m = game["homeTeam"]["statistics"].get("threePointersMade",0) + game["awayTeam"]["statistics"].get("threePointersMade",0)
        diff = abs(a_score - h_score)

        if t3a >= cfg["alerts"]["三分铁"]["min_attempts"] and t3m <= cfg["alerts"]["三分铁"]["max_made"] and f"3{gid}" not in st.session_state.seen:
            st.markdown(f'<div style="background:#ff0066;color:white;padding:20px;font-size:28px">三分铁！{t3a}投{t3m}中 → 皇冠买总分小</div>', unsafe_allow_html=True)
            st.markdown(f"[立刻买总分小](https://{cfg['crown_domain']}/live/nba/{gid})")
            st.session_state.seen.add(f"3{gid}")
            send_wechat("三分铁炸了！", f"{score_str}\n{t3a}投{t3m}中\n快买总分小！")
            log_alert("三分铁", score_str, f"{t3a}投{t3m}中")

        if mins <= cfg["alerts"]["垃圾时间"]["max_minutes"] and diff >= cfg["alerts"]["垃圾时间"]["min_diff"] and f"g{gid}" not in st.session_state.seen:
            st.markdown(f'<div style="background:#9933ff;color:white;padding:20px;font-size:28px">垃圾时间！分差{diff} → 皇冠买总分小</div>', unsafe_allow_html=True)
            st.markdown(f"[立刻买总分小](https://{cfg['crown_domain']}/live/nba/{gid})")
            st.session_state.seen.add(f"g{gid}")
            send_wechat("垃圾时间来了！", f"{score_str}\n分差{diff} → 买总分小！")
            log_alert("垃圾时间", score_str, f"分差{diff}")

        for p in game.get("watch_players", []):
            name = p["nameZh"]
            pts = p["points"]
            reb = p["rebounds"]
            mins_played = p["minutes"]

            if pts in cfg["alerts"]["球员得分"]["points"] and mins_played <= cfg["alerts"]["球员得分"]["min_minutes"] and f"p{gid}{name}" not in st.session_state.seen:
                st.markdown(f'<div style="background:#ff0066;color:gold;padding:20px;font-size:32px">得分王炸！{name} {pts}分 只上{mins_played}分钟 → 买大{pts+0.5}</div>', unsafe_allow_html=True)
                st.session_state.seen.add(f"p{gid}{name}")
                send_wechat("得分王炸！", f"{score_str}\n{name}已{pts}分 只上{mins_played}分钟 → 买大{pts+0.5}")
                log_alert("球员得分", score_str, f"{name}{pts}分")

            if reb in cfg["alerts"]["球员篮板"]["rebounds"] and mins_played <= cfg["alerts"]["球员篮板"]["min_minutes"] and f"r{gid}{name}" not in st.session_state.seen:
                st.markdown(f'<div style="background:#0066ff;color:yellow;padding:20px;font-size:32px">篮板王炸！{name} {reb}板 只上{mins_played}分钟 → 买大{reb+0.5}</div>', unsafe_allow_html=True)
                st.session_state.seen.add(f"r{gid}{name}")
                send_wechat("篮板王炸！", f"{score_str}\n{name}已{reb}板 只上{mins_played}分钟 → 买大{reb+0.5}")
                log_alert("球员篮板", score_str, f"{name}{reb}板")

    except:
        continue

time.sleep(cfg.get("refresh_seconds", 3))
st.rerun()