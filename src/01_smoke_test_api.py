# src/01_smoke_test_api.py

# ✅ HTTP 요청을 보내기 위해 requests 사용
import requests  # API 호출용
# ✅ .env 로드를 위해 dotenv 사용
from dotenv import load_dotenv  # .env를 읽어오는 함수
# ✅ 환경변수 읽기 위해 os 사용
import os  # os.getenv로 .env 값 가져오기

load_dotenv()  # ✅ .env 로드

service_key = os.getenv("MOLIT_SERVICE_KEY")  # ✅ 서비스키 가져오기
trade_url = os.getenv("APT_TRADE_URL")  # ✅ 매매 요청주소 가져오기
rent_url = os.getenv("APT_RENT_URL")  # ✅ 전월세 요청주소 가져오기

# ✅ 테스트용 파라미터(네 region_list.csv 첫 행 코드로 해도 됨)
lawd_cd = "41110"  # ✅ 법정동코드 앞 5자리(시군구 코드)
deal_ymd = "202501"  # ✅ 계약년월(YYYYMM)

# ✅ 공통 파라미터 구성
params = {
    "serviceKey": service_key,  # ✅ 인증키
    "LAWD_CD": lawd_cd,  # ✅ 지역코드(앞 5자리)
    "DEAL_YMD": deal_ymd,  # ✅ 계약년월(6자리)
    "numOfRows": 10,  # ✅ 테스트니까 10개만
    "pageNo": 1,  # ✅ 첫 페이지
}

# ✅ 매매 API 호출
trade_resp = requests.get(trade_url, params=params, timeout=30)  # ✅ 30초 타임아웃
print("\n[매매] status_code =", trade_resp.status_code)  # ✅ 200이면 성공 가능성 높음
print("[매매] body(앞 300글자) =")
print(trade_resp.text[:300])  # ✅ 너무 길어서 앞부분만 확인

# ✅ 전월세 API 호출
rent_resp = requests.get(rent_url, params=params, timeout=30)  # ✅ 30초 타임아웃
print("\n[전월세] status_code =", rent_resp.status_code)  # ✅ 200이면 성공 가능성 높음
print("[전월세] body(앞 300글자) =")
print(rent_resp.text[:300])  # ✅ 앞부분만 확인
