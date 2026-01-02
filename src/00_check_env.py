# src/00_check_env.py

# ✅ .env 파일에서 환경변수를 로드하기 위해 import
from dotenv import load_dotenv  # .env를 읽어 OS 환경변수로 올려주는 함수가 들어있음
import os  # 환경변수(os.getenv)를 읽기 위해 필요

load_dotenv()  # ✅ 현재 폴더(프로젝트 루트)의 .env를 찾아 읽어서 환경변수로 등록

key = os.getenv("MOLIT_SERVICE_KEY")  # ✅ .env에 저장한 인증키를 가져옴

print("키 로드됨?", "YES" if key else "NO")  # ✅ 키가 None/빈값이면 NO, 있으면 YES
print("키 길이:", len(key) if key else 0)  # ✅ 키 길이(숫자)가 0이면 로드 실패
print("앞 4글자:", key[:4] if key else "")  # ✅ 키 전체는 출력하지 말고 앞 4글자만 확인
