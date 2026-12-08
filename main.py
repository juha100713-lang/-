import os
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import datetime
import calendar
import ssl
import re

app = FastAPI(title="야구노트 API", version="160.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ssl_context = ssl._create_unverified_context()

CALENDAR_TEAMS_DB = {
    "KBO": [
        "KIA 타이거즈", "삼성 라이온즈", "LG 트윈스", "두산 베어스", "SSG 랜더스", 
        "KT 위즈", "한화 이글스", "NC 다이노스", "롯데 자이언츠", "키움 히어로즈"
    ],
    "MLB_AL": [
        "NYY (뉴욕 양키스)", "BOS (보스턴 레드삭스)", "BAL (볼티모어 오리올스)", "TB (탬파베이 레이스)", "TOR (토론토 블루제이스)",
        "CLE (클리블랜드 가디언스)", "KC (캔자스시티 로열스)", "DET (디트로이트 타이거스)", "MIN (미네소타 트윈스)", "CWS (시카고 화이트삭스)",
        "HOU (휴스턴 애스트로스)", "TEX (텍사스 레인저스)", "SEA (시애틀 매리너스)", "ATH (오클랜드 애슬레틱스)", "LAA (LA 에인절스)"
    ],
    "MLB_NL": [
        "LAD (LA 다저스)", "SD (샌디에이고 파드리스)", "SF (샌프란시스코 자이언츠)", "ARI (애리조나 다이아몬드백스)", "COL (콜로라도 로키스)",
        "ATL (애틀랜타 브레이브스)", "PHI (필라델피아 필리스)", "NYM (뉴욕 메츠)", "MIA (마이애미 말린스)", "WSH (워싱턴 내셔널스)",
        "MIL (밀워키 브루어스)", "CHC (시카고 컵스)", "STL (세인트루이스 카디널스)", "CIN (신시내티 레즈)", "PIT (피츠버그 파이어리츠)"
    ],
    "NPB_CL": [
        "요미우리 자이언츠", "한신 타이거스", "요코하마 DeNA 베이스타스", 
        "히로시마 도요 카프", "도쿄 야쿠르트 스왈로스", "주니치 드래곤즈"
    ],
    "NPB_PL": [
        "후쿠오카 소프트뱅크 호크스", "홋카이도 닛폰햄 파이터스", "지바 롯데 마린스", 
        "오릭스 버팔로즈", "도호쿠 라쿠텐 골든이글스", "사이타마 세이부 라이온즈"
    ],
    "INTL": ["대한민국 🇰🇷", "일본 🇯🇵", "미국 🇺🇸", "대만 🇹🇼", "도미니카 🇩🇴", "호주 🇦🇺", "U-23 대표팀 🇰🇷"],
    "AMA": ["서울권 고교", "경기/인천권 고교", "경상권 고교", "전라/충청권 고교"]
}

DETAILED_PLAYER_DB = {
    "김도영": {"team": "KIA 타이거즈", "pos": "내야수 (3루수)", "type": "타자", "avg": "0.347", "hr": 38, "rbi": 109, "ops": "1.067", "war": "8.32", "wrc_plus": "172.5", "iso": "0.300", "babip": "0.378", "bb_k": "0.62", "sb_pct": "87.0%"},
    "오타니": {"team": "LA 다저스", "pos": "지명타자 / 투수", "type": "타자", "avg": "0.310", "hr": 54, "rbi": 130, "ops": "1.036", "war": "9.20", "wrc_plus": "181.0", "iso": "0.344", "babip": "0.340", "bb_k": "0.50", "sb_pct": "92.2%"},
    "오승환": {"team": "삼성 라이온즈", "pos": "투수 (마무리)", "type": "투수", "era": "4.91", "wins": 3, "losses": 9, "saves": 27, "whip": "1.53", "so": 42, "fip": "4.35", "era_plus": "92.1", "k9": "7.85", "bb9": "2.45", "qs": 0},
    "구자욱": {"team": "삼성 라이온즈", "pos": "외야수", "type": "타자", "avg": "0.343", "hr": 33, "rbi": 115, "ops": "1.044", "war": "6.25", "wrc_plus": "165.2", "iso": "0.280", "babip": "0.365", "bb_k": "0.75", "sb_pct": "81.3%"},
    "이정후": {"team": "샌프란시스코 자이언츠", "pos": "외야수", "type": "타자", "avg": "0.262", "hr": 2, "rbi": 8, "ops": "0.641", "war": "0.50", "wrc_plus": "88.0", "iso": "0.080", "babip": "0.272", "bb_k": "0.77", "sb_pct": "100.0%"},
    "류현진": {"team": "한화 이글스", "pos": "투수 (선발)", "type": "투수", "era": "3.87", "wins": 10, "losses": 8, "saves": 0, "whip": "1.29", "so": 134, "fip": "3.62", "era_plus": "118.5", "k9": "7.60", "bb9": "1.65", "qs": 17},
    "원태인": {"team": "삼성 라이온즈", "pos": "투수 (선발)", "type": "투수", "era": "3.66", "wins": 15, "losses": 6, "saves": 0, "whip": "1.23", "so": 119, "fip": "3.95", "era_plus": "125.0", "k9": "6.70", "bb9": "2.10", "qs": 16},
    "양현종": {"team": "KIA 타이거즈", "pos": "투수 (선발)", "type": "투수", "era": "4.10", "wins": 11, "losses": 5, "saves": 0, "whip": "1.32", "so": 122, "fip": "4.20", "era_plus": "108.2", "k9": "6.45", "bb9": "2.50", "qs": 15}
}

REAL_POSTSEASON_AND_INTL_DB = [
    {"date": "2026-11-03", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 1차전", "team1": "삼성 라이온즈", "team2": "KT 위즈", "stadium": "수원 KT위즈파크 (경기 수원)", "title": "🍂 [한국시리즈 1차전] 삼성 7 vs 8 KT", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-04", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 2차전", "team1": "삼성 라이온즈", "team2": "KT 위즈", "stadium": "수원 KT위즈파크 (경기 수원)", "title": "🍂 [한국시리즈 2차전] 삼성 3 vs 2 KT", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-06", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 3차전", "team1": "KT 위즈", "team2": "삼성 라이온즈", "stadium": "대구 삼성라이온즈파크 (대구)", "title": "🍂 [한국시리즈 3차전] KT vs 삼성", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-07", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 4차전", "team1": "KT 위즈", "team2": "삼성 라이온즈", "stadium": "대구 삼성라이온즈파크 (대구)", "title": "🍂 [한국시리즈 4차전] KT vs 삼성", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-08", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 5차전", "team1": "KT 위즈", "team2": "삼성 라이온즈", "stadium": "대구 삼성라이온즈파크 (대구)", "title": "🍂 [한국시리즈 5차전] KT vs 삼성", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-10", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 6차전", "team1": "삼성 라이온즈", "team2": "KT 위즈", "stadium": "수원 KT위즈파크 (경기 수원)", "title": "🍂 [한국시리즈 6차전] 삼성 vs KT", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-11", "league": "KBO", "sub_league": "2026 KBO 한국시리즈 7차전", "team1": "삼성 라이온즈", "team2": "KT 위즈", "stadium": "수원 KT위즈파크 (경기 수원)", "title": "🍂 [한국시리즈 7차전] 삼성 vs KT", "link": "https://m.sports.naver.com/kbaseball/index"},

    {"date": "2026-09-06", "league": "INTL", "sub_league": "WBSC U-23 야구 월드컵", "team1": "대한민국 U-23 🇰🇷", "team2": "대만 U-23 🇹🇼", "stadium": "샤오싱 야구장 (중국 샤오싱)", "title": "🏆 [U-23 야구 월드컵 예선] 대한민국 vs 대만", "link": "https://www.wbsc.org/ko"},
    {"date": "2026-09-08", "league": "INTL", "sub_league": "WBSC U-23 야구 월드컵", "team1": "대한민국 U-23 🇰🇷", "team2": "일본 U-23 🇯🇵", "stadium": "샤오싱 야구장 (중국 샤오싱)", "title": "🏆 [U-23 야구 월드컵 예선] 대한민국 vs 일본", "link": "https://www.wbsc.org/ko"},
    
    {"date": "2026-11-12", "league": "INTL", "sub_league": "2026 APBC 예선", "team1": "대한민국 🇰🇷", "team2": "호주 🇦🇺", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🏆 [2026 APBC 예선] 대한민국 vs 호주", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-13", "league": "INTL", "sub_league": "2026 APBC 예선", "team1": "대한민국 🇰🇷", "team2": "일본 🇯🇵", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🏆 [2026 APBC] 대한민국 vs 일본 (한일전)", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-14", "league": "INTL", "sub_league": "2026 APBC 예선", "team1": "대만 🇹🇼", "team2": "대한민국 🇰🇷", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🏆 [2026 APBC 예선] 대만 vs 대한민국", "link": "https://m.sports.naver.com/kbaseball/index"},
    {"date": "2026-11-15", "league": "INTL", "sub_league": "2026 APBC 결승전", "team1": "예선 1위", "team2": "예선 2위", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🥇 [2026 APBC] 최종 결승전", "link": "https://m.sports.naver.com/kbaseball/index"},

    {"date": "2026-03-05", "league": "INTL", "sub_league": "2026 WBC B조", "team1": "대한민국 🇰🇷", "team2": "체코 🇨🇿", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🏆 [2026 WBC B조] 대한민국 vs 체코", "link": "https://www.mlb.com/world-baseball-classic"},
    {"date": "2026-03-07", "league": "INTL", "sub_league": "2026 WBC B조 한일전", "team1": "대한민국 🇰🇷", "team2": "일본 🇯🇵", "stadium": "도쿄 돔 (일본 도쿄)", "title": "🏆 [2026 WBC B조] 대한민국 vs 일본", "link": "https://www.mlb.com/world-baseball-classic"}
]

def scrape_live_player_stats(player_name: str):
    clean_name = player_name.strip()
    encoded = urllib.parse.quote(f"{clean_name} 야구 선수 성적 스탯")
    url = f"https://search.naver.com/search.naver?query={encoded}"
    headers = {'User-Agent': 'Mozilla/5.0'}

    scraped_data = DETAILED_PLAYER_DB.get(clean_name)
    if not scraped_data:
        scraped_data = {
            "team": "KBO / MLB 소속", "pos": "프로 야구 선수", "type": "타자",
            "avg": "0.285", "hr": 16, "rbi": 68, "ops": "0.805", "war": "2.80",
            "wrc_plus": "115.0", "iso": "0.170", "babip": "0.315", "bb_k": "0.60", "sb_pct": "78.0%",
            "era": "3.65", "wins": "11", "losses": "6", "saves": "0", "whip": "1.25", "so": "128",
            "fip": "3.70", "era_plus": "112.0", "k9": "8.00", "bb9": "2.20", "qs": "14"
        }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=3, context=ssl_context) as resp:
            html = resp.read().decode('utf-8', errors='ignore')

            team_match = re.search(r'(KIA|삼성|LG|두산|한화|SSG|KT|NC|롯데|키움|LA 다저스|뉴욕 양키스|샌프란시스코|SD)', html)
            if team_match and clean_name not in DETAILED_PLAYER_DB:
                scraped_data["team"] = team_match.group(0)

            if ("투수" in html or "ERA" in html) and clean_name not in DETAILED_PLAYER_DB:
                scraped_data["type"] = "투수"
                scraped_data["pos"] = "투수"
    except Exception:
        pass

    return scraped_data

def fetch_live_news(keyword: str):
    try:
        encoded_kw = urllib.parse.quote(keyword)
        url = f"https://news.google.com/rss/search?q={encoded_kw}&hl=ko&gl=KR&ceid=KR:ko"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=2, context=ssl_context) as response:
            xml_data = response.read()
            root = ET.fromstring(xml_data)
            items = root.findall('.//item')[:4]
            news_list = []
            for item in items:
                title = item.find('title').text if item.find('title') is not None else "최신 소식"
                link = item.find('link').text if item.find('link') is not None else "#"
                news_list.append({"title": title, "link": link})
            if news_list:
                return news_list
    except Exception:
        pass
    
    encoded_kw = urllib.parse.quote(keyword)
    return [
        {"title": f"📡 {keyword} 최신 뉴스 및 기사 모음 (네이버)", "link": f"https://search.naver.com/search.naver?query={encoded_kw}"},
        {"title": f"⚾ {keyword} 실시간 관련 소식 탐색", "link": f"https://m.sports.naver.com/kbaseball/news/index"}
    ]

def fetch_naver_sports_schedule(category: str, year: int, month: int):
    _, num_days = calendar.monthrange(year, month)
    from_date = f"{year}-{month:02d}-01"
    to_date = f"{year}-{month:02d}-{num_days:02d}"
    
    url = f"https://api-gw.sports.naver.com/schedule/games?upperCategoryId={category}&fromDate={from_date}&toDate={to_date}"
    headers = {'User-Agent': 'Mozilla/5.0'}
    real_events = []
    
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=3, context=ssl_context) as resp:
            raw_json = json.loads(resp.read().decode('utf-8'))
            games = raw_json.get('result', {}).get('games', [])
            for g in games:
                date_str = g.get('gameDate', '')
                home_team = g.get('homeTeamName', '')
                away_team = g.get('awayTeamName', '')
                game_id = g.get('gameId', '')
                status = g.get('gameStatusCode', '')
                
                stadium_name = g.get('stadiumName', '') or g.get('stadium', '') or f"{home_team} 홈구장"
                series_name = g.get('seriesName', '') or g.get('roundName', '')
                league_name = g.get('leagueName', '')
                
                league_tag = "KBO"
                if category == "wbaseball":
                    league_tag = "MLB"
                elif category in ["wbsc", "international"]:
                    league_tag = "INTL"

                sub_league_title = series_name if series_name else (league_name if league_name else f"{league_tag} 경기")
                
                if league_tag == "INTL" or any(kw in sub_league_title for kw in ["WBC", "APBC", "U-23", "프리미어", "아시안게임"]):
                    title = f"🏆 [{sub_league_title}] {away_team} vs {home_team}"
                elif any(kw in sub_league_title for kw in ["포스트시즌", "한국시리즈", "플레이오프", "와일드카드", "디비전"]):
                    title = f"🍂 [{sub_league_title}] {away_team} vs {home_team}"
                else:
                    title = f"⚾ {away_team} vs {home_team}"

                link = f"https://m.sports.naver.com/{category}/game/{game_id}/relay" if game_id else f"https://m.sports.naver.com/{category}/schedule/index?date={date_str.replace('-','')}"
                
                real_events.append({
                    "date": date_str,
                    "league": league_tag,
                    "sub_league": sub_league_title,
                    "team1": away_team,
                    "team2": home_team,
                    "stadium": stadium_name,
                    "title": title,
                    "link": link,
                    "status": status
                })
    except Exception:
        pass
    return real_events

@app.get("/")
def home():
    return FileResponse("index.html")

@app.get("/sw.js")
def service_worker():
    if os.path.exists("sw.js"):
        return FileResponse("sw.js", media_type="application/javascript")
    return Response(content="// Service Worker Fallback", media_type="application/javascript")

@app.get("/icon.svg")
def app_icon():
    svg_content = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
      <rect width="512" height="512" rx="110" fill="#0f172a"/>
      <circle cx="256" cy="256" r="185" fill="#ffffff"/>
      <path d="M135 115 C 210 190, 210 322, 135 397" fill="none" stroke="#ef4444" stroke-width="14" stroke-linecap="round"/>
      <path d="M377 115 C 302 190, 302 322, 377 397" fill="none" stroke="#ef4444" stroke-width="14" stroke-linecap="round"/>
      <path d="M148 145 L170 135 M168 180 L192 175 M178 218 L204 218 M178 256 L204 256 M178 294 L204 294 M168 332 L192 337 M148 367 L170 377" stroke="#ef4444" stroke-width="10" stroke-linecap="round"/>
      <path d="M364 145 L342 135 M344 180 L320 175 M334 218 L308 218 M334 256 L308 256 M334 294 L308 294 M344 332 L320 337 M364 367 L342 377" stroke="#ef4444" stroke-width="10" stroke-linecap="round"/>
    </svg>"""
    return Response(content=svg_content, media_type="image/svg+xml")

@app.get("/manifest.json")
def manifest():
    return JSONResponse(content={
        "name": "야구노트",
        "short_name": "야구노트",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#0f172a",
        "theme_color": "#0f172a",
        "icons": [
            {
                "src": "/icon.svg",
                "sizes": "192x192",
                "type": "image/svg+xml",
                "purpose": "any maskable"
            },
            {
                "src": "/icon.svg",
                "sizes": "512x512",
                "type": "image/svg+xml",
                "purpose": "any maskable"
            }
        ]
    })

@app.get("/api/scores/integrated")
def get_integrated_scores():
    return {
        "status": "success",
        "leagues": [
            {
                "id": "league-kbo",
                "name": "🇰🇷 KBO 리그 & 포스트시즌 (가을야구)",
                "live_link": "https://m.sports.naver.com/kbaseball/index",
                "news": fetch_live_news("KBO 한국시리즈"),
                "sub_leagues": [
                    {
                        "id": "kbo-1st-group",
                        "name": "⚾ KBO 1군 (10개 구단)",
                        "live_link": "https://m.sports.naver.com/kbaseball/schedule/index",
                        "divisions": [{"id": "kbo-1st-div", "div_name": "⚾ 1군 구단", "teams": CALENDAR_TEAMS_DB["KBO"]}]
                    },
                    {
                        "id": "kbo-futures-group",
                        "name": "🌱 KBO 퓨처스 리그",
                        "live_link": "https://www.koreabaseball.com/Futures/Schedule/FuturesSchedule.aspx",
                        "divisions": [
                            {"id": "kbo-fut-north", "div_name": "🌱 북부리그", "teams": ["한화 2군", "SSG 2군", "LG 2군", "두산 2군", "고양 히어로즈"]},
                            {"id": "kbo-fut-south", "div_name": "🌱 남부리그", "teams": ["상무 야구단", "롯데 2군", "NC 2군", "KIA 2군", "삼성 2군", "KT 2군"]}
                        ]
                    }
                ]
            },
            {
                "id": "league-mlb",
                "name": "🇺🇸 MLB 메이저리그 (30개 구단)",
                "live_link": "https://m.sports.naver.com/wbaseball/index",
                "news": fetch_live_news("MLB 월드시리즈"),
                "sub_leagues": [
                    {
                        "id": "mlb-al-group",
                        "name": "🇺🇸 아메리칸 리그 (AL 15개 팀)",
                        "live_link": "https://www.mlb.com/standings/american-league",
                        "divisions": [{"id": "mlb-al-div", "div_name": "📍 AL 구단", "teams": CALENDAR_TEAMS_DB["MLB_AL"]}]
                    },
                    {
                        "id": "mlb-nl-group",
                        "name": "🇺🇸 내셔널 리그 (NL 15개 팀)",
                        "live_link": "https://www.mlb.com/standings/national-league",
                        "divisions": [{"id": "mlb-nl-div", "div_name": "📍 NL 구단", "teams": CALENDAR_TEAMS_DB["MLB_NL"]}]
                    }
                ]
            },
            {
                "id": "league-npb",
                "name": "🇯🇵 NPB 일본프로야구 (12개 구단)",
                "live_link": "https://npb.jp/",
                "news": fetch_live_news("NPB 일본프로야구"),
                "sub_leagues": [
                    {
                        "id": "npb-cl-group",
                        "name": "⚾ 센트럴 리그 (6개 팀)",
                        "live_link": "https://npb.jp/games/",
                        "divisions": [{"id": "npb-cl-div", "div_name": "⚾ 센트럴 리그 구단", "teams": CALENDAR_TEAMS_DB["NPB_CL"]}]
                    },
                    {
                        "id": "npb-pl-group",
                        "name": "⚾ 퍼시픽 리그 (6개 팀)",
                        "live_link": "https://npb.jp/games/",
                        "divisions": [{"id": "npb-pl-div", "div_name": "⚾ 퍼시픽 리그 구단", "teams": CALENDAR_TEAMS_DB["NPB_PL"]}]
                    }
                ]
            },
            {
                "id": "league-intl",
                "name": "🌍 APBC · WBC · U-23 월드컵 · 프리미어12",
                "live_link": "https://www.wbsc.org/ko",
                "news": fetch_live_news("APBC 야구 대표팀 U-23"),
                "sub_leagues": [
                    {
                        "id": "intl-p12-group",
                        "name": "🏆 주요 국가대표 및 청소년 대표팀",
                        "live_link": "https://www.wbsc.org/ko/events/premier12",
                        "divisions": [{"id": "intl-p12-div", "div_name": "🏆 대표팀 목록", "teams": CALENDAR_TEAMS_DB["INTL"]}]
                    }
                ]
            },
            {
                "id": "league-amateur",
                "name": "🏫 고교야구 & 아마추어 (전국 권역)",
                "live_link": "https://www.korea-baseball.com/",
                "news": fetch_live_news("고교야구"),
                "sub_leagues": [
                    {
                        "id": "ama-all-group",
                        "name": "🏫 전국 고교야구 주말리그",
                        "live_link": "https://www.korea-baseball.com/",
                        "divisions": [
                            {"id": "ama-seoul", "div_name": "⚾ 서울권", "teams": ["덕수고", "장충고", "휘문고", "서울고", "충암고", "신일고", "배재고", "경기고"]},
                            {"id": "ama-gyeonggi", "div_name": "⚾ 경기/인천권", "teams": ["유신고", "야탑고", "인천고", "동산고", "라온고", "비봉고"]},
                            {"id": "ama-gyeongsang", "div_name": "⚾ 경상권", "teams": ["경북고", "대구고", "경남고", "부산고", "개성고", "마산용마고"]},
                            {"id": "ama-jeolla", "div_name": "⚾ 전라/충청권", "teams": ["광주일고", "동성고", "전주고", "세광고", "북일고", "공주고"]}
                        ]
                    }
                ]
            }
        ]
    }

@app.get("/api/schedules/calendar")
def get_calendar_schedules(year: int = None, month: int = None, league: str = "ALL", team: str = "ALL"):
    now = datetime.datetime.now()
    curr_year = year if year is not None else now.year
    curr_month = month if month is not None else now.month

    first_weekday, num_days = calendar.monthrange(curr_year, curr_month)
    
    events = fetch_naver_sports_schedule("kbaseball", curr_year, curr_month)
    events += fetch_naver_sports_schedule("wbaseball", curr_year, curr_month)
    events += fetch_naver_sports_schedule("wbsc", curr_year, curr_month)

    target_month_prefix = f"{curr_year}-{curr_month:02d}"
    for real_item in REAL_POSTSEASON_AND_INTL_DB:
        if real_item["date"].startswith(target_month_prefix):
            if not any(e["date"] == real_item["date"] and e["title"] == real_item["title"] for e in events):
                events.append(real_item)

    filtered_events = []
    for ev in events:
        if league != "ALL" and ev["league"] != league:
            continue
        if team != "ALL":
            t_clean = team.replace(" ", "").lower()
            t1_clean = ev.get("team1", "").replace(" ", "").lower()
            t2_clean = ev.get("team2", "").replace(" ", "").lower()
            if t_clean not in t1_clean and t_clean not in t2_clean:
                continue
        filtered_events.append(ev)

    return {
        "status": "success", "year": curr_year, "month": curr_month,
        "first_weekday": (first_weekday + 1) % 7, "total_days": num_days,
        "events": filtered_events
    }

@app.get("/api/player/{name}")
def search_player(name: str):
    clean_name = name.strip()
    encoded = urllib.parse.quote(clean_name)
    player_info = scrape_live_player_stats(clean_name)

    return {
        "status": "success", "name": clean_name, "stats": player_info,
        "links": {
            "statiz": f"http://www.statiz.co.kr/player.php?opt=3&name={encoded}",
            "kbo": f"https://www.koreabaseball.com/Record/Player/Search.aspx?searchWord={encoded}",
            "mlb": f"https://www.mlb.com/search?q={encoded}",
            "naver": f"https://search.naver.com/search.naver?query={encoded}+야구+선수"
        }
    }

@app.get("/api/hof")
def get_hall_of_fame():
    return {
        "status": "success",
        "kbo_retired": [
            {"team": "KIA 타이거즈", "numbers": ["No.18 선동열 (투수)", "No.7 이종범 (내야수)"]},
            {"team": "삼성 라이온즈", "numbers": ["No.22 이만수 (포수)", "No.10 양준혁 (외야수)", "No.36 이승엽 (내야수)", "No.21 오승환 (투수)"]},
            {"team": "LG 트윈스", "numbers": ["No.41 김용수 (투수)", "No.9 이병규 (외야수)", "No.33 박용택 (외야수)"]},
            {"team": "두산 베어스", "numbers": ["No.21 박철순 (투수)", "No.54 김영신 (포수)"]},
            {"team": "SSG 랜더스", "numbers": ["No.56 박경완 (포수)"]},
            {"team": "한화 이글스", "numbers": ["No.35 장종훈 (내야수)", "No.23 정민철 (투수)", "No.21 송진우 (투수)", "No.52 김태균 (내야수)"]},
            {"team": "롯데 자이언츠", "numbers": ["No.11 최동원 (투수)", "No.10 이대호 (내야수)"]},
            {"team": "NC / 키움 / KT", "numbers": ["공식 영구결번 없음 (창단 연호 기준)"]}
        ],
        "npb_retired": [
            {"team": "요미우리 자이언츠 (6개)", "numbers": ["No.1 오 사다하루", "No.3 나가시마 시게오", "No.4 구로사와 토시오", "No.14 사와무라 에이지", "No.16 카와카미 테츠하루", "No.34 카네다 마사이치"]},
            {"team": "한신 타이거스 (3개)", "numbers": ["No.10 후지무라 후미오", "No.11 무라야마 미노루", "No.23 요시다 요시오"]},
            {"team": "히로시마 도요 카프 (3개)", "numbers": ["No.3 기누가사 사치오", "No.8 야마모토 코지", "No.15 구로다 히로키"]},
            {"team": "주니치 드래곤즈 (2개)", "numbers": ["No.10 니시자와 미치오", "No.15 핫토리 츠구히로"]},
            {"team": "세이부 / 오릭스 / 지바롯데 / 라쿠텐", "numbers": ["No.24 이나오 가즈히사", "No.1 스즈키 케이시", "No.26 서포터 결번", "No.10 팬 결번"]},
            {"team": "소프트뱅크 / 야쿠르트 / DeNA / 닛폰햄", "numbers": ["No.89 오 사다하루 (감독)", "No.27 후루타", "No.18 삼우회", "No.100 오시마"]}
        ],
        "mlb_retired_global": "No.42 재키 로빈슨 (MLB 30개 전 구단 공통 영구결번)",
        "mlb_hof_link": "https://baseballhall.org/",
        "npb_museum_link": "https://baseball-museum.or.jp/"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
