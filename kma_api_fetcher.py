import os
import requests
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv
import logging
from tqdm import tqdm

logger = logging.getLogger(__name__)

class KMAApiFetcher:
    """
    기상청 공공데이터포털 API를 통해 ASOS/AWS 일별 자료를 다운로드하는 클래스
    """
    def __init__(self):
        load_dotenv()
        self.api_key = os.getenv("KMA_API_KEY")
        if not self.api_key or "여기에" in self.api_key:
            raise ValueError("KMA_API_KEY가 설정되지 않았습니다. .env 파일을 확인해주세요.")
            
        self.base_url = "http://apis.data.go.kr/1360000/AsosDalyInfoService/getWthrDataList"
        # AWS 일별 데이터 API는 종종 별도의 엔드포인트를 사용하거나 관측값이 제한적일 수 있으나 기본 구조는 유사합니다.
        
        self.raw_dir = Path("data/01_raw")
        self.raw_dir.mkdir(parents=True, exist_ok=True)

    def fetch_asos_daily(self, start_date: str, end_date: str, stn_id: int = 108) -> pd.DataFrame:
        """
        특정 관측소의 일별 ASOS 데이터를 가져옵니다.
        :param start_date: YYYYMMDD 형식 (예: "20230101")
        :param end_date: YYYYMMDD 형식 (예: "20231231")
        :param stn_id: 관측소 번호 (108 = 서울)
        """
        params = {
            "serviceKey": self.api_key,
            "pageNo": 1,
            "numOfRows": 999, # 한 번에 가져올 최대 개수 (최대 999)
            "dataType": "JSON",
            "dataCd": "ASOS",
            "dateCd": "DAY",
            "startDt": start_date,
            "endDt": end_date,
            "stnIds": stn_id
        }
        
        logger.info(f"Fetching ASOS data for station {stn_id} from {start_date} to {end_date}...")
        
        # 기상청 API는 API키 디코딩/인코딩 이슈가 잦으므로 주의
        response = requests.get(self.base_url, params=params)
        
        if response.status_code != 200:
            logger.error(f"API 요청 실패: {response.status_code}")
            return pd.DataFrame()
            
        data = response.json()
        
        try:
            items = data['response']['body']['items']['item']
            df = pd.DataFrame(items)
            
            # 숫자형 컬럼 변환
            numeric_cols = ['avgTa', 'maxTa', 'minTa'] # 평균, 최고, 최저 기온
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    
            logger.info(f"Successfully fetched {len(df)} rows.")
            return df
        except KeyError as e:
            logger.error(f"데이터 파싱 오류 (API 키나 파라미터를 확인하세요): {data}")
            return pd.DataFrame()

    def fetch_aws_daily(self, start_date: str, end_date: str, stn_id: int) -> pd.DataFrame:
        """
        특정 관측소의 일별 AWS 데이터를 가져옵니다.
        """
        params = {
            "serviceKey": self.api_key,
            "pageNo": 1,
            "numOfRows": 999,
            "dataType": "JSON",
            "dataCd": "AWS",  # AWS 데이터 코드
            "dateCd": "DAY",
            "startDt": start_date,
            "endDt": end_date,
            "stnIds": stn_id
        }
        
        logger.info(f"Fetching AWS data for station {stn_id} from {start_date} to {end_date}...")
        
        response = requests.get(self.base_url, params=params)
        
        if response.status_code != 200:
            logger.error(f"API 요청 실패: {response.status_code}")
            return pd.DataFrame()
            
        data = response.json()
        
        try:
            items = data['response']['body']['items']['item']
            df = pd.DataFrame(items)
            
            numeric_cols = ['avgTa', 'maxTa', 'minTa']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
                    
            logger.info(f"Successfully fetched {len(df)} AWS rows.")
            return df
        except KeyError as e:
            logger.error(f"AWS 데이터 파싱 오류: {data}")
            return pd.DataFrame()

    def save_to_csv(self, df: pd.DataFrame, file_name: str):
        """
        데이터프레임을 raw 폴더에 저장합니다.
        """
        if df.empty:
            logger.warning("저장할 데이터가 없습니다.")
            return
            
        file_path = self.raw_dir / file_name
        # 기상자료포털에서 다운받는 CSV와 유사한 형태로 만들기 위해 컬럼명을 한글로 매핑하거나 원본 유지 가능
        rename_dict = {
            "stnId": "지점",
            "stnNm": "지점명",
            "tm": "일시",
            "avgTa": "평균기온(°C)",
            "maxTa": "최고기온(°C)",
            "minTa": "최저기온(°C)"
        }
        df_renamed = df.rename(columns=rename_dict)
        
        df_renamed.to_csv(file_path, index=False, encoding='cp949')
        logger.info(f"Data saved to {file_path}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 사용 예시
    # fetcher = KMAApiFetcher()
    # df = fetcher.fetch_asos_daily(start_date="20230101", end_date="20231231", stn_id=108)
    # fetcher.save_to_csv(df, "ASOS_108_2023.csv")
    print("API Fetcher 스크립트가 생성되었습니다. .env 파일에 API 키를 입력한 후 사용하세요.")
