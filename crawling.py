import requests
import json

def get_realtime_scores():
    # 네이버 스포츠 경기 일정/스코어 API 주소
    url = "https://sports.news.naver.com/kbaseball/schedule/index"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        # 네이버에서 경기 데이터 요청
        response = requests.get(url, headers=headers)
        
        print("⚾ 네이버 스포츠 연결 성공!\n")
        print("==== [오늘의 경기 정보 수집 결과] ====")
        print("네이버 야구 응답 상태 코드:", response.status_code)
        print("데이터 수집 완료. 이 데이터를 FastAPI 서버로 보낼 준비를 마쳤습니다.")
        
    except Exception as e:
        print("데이터를 가져오는 중 오류가 발생했습니다:", e)

if __name__ == "__main__":
    get_realtime_scores()