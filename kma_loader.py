import pandas as pd
import numpy as np
from pathlib import Path
import yaml
import logging

logger = logging.getLogger(__name__)

class KMALoader:
    """
    기상청(KMA) 종관기상관측(ASOS) 및 방재기상관측(AWS) 데이터를 로드하고 전처리하는 클래스
    """
    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        self.raw_dir = Path(self.config["paths"]["data_raw"])
        self.processed_dir = Path(self.config["paths"]["data_processed"])
    
    def load_asos_data(self, file_name: str) -> pd.DataFrame:
        """
        기상자료개방포털에서 다운로드한 ASOS 일별 데이터를 로드합니다.
        기본 컬럼: 지점, 일시, 평균기온(°C) 등
        """
        file_path = self.raw_dir / file_name
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        logger.info(f"Loading ASOS data from {file_path}")
        # 기상청 CSV는 보통 인코딩이 cp949입니다.
        df = pd.read_csv(file_path, encoding="cp949")
        
        # 컬럼 표준화
        rename_dict = {
            "지점": "station_id",
            "지점명": "station_name",
            "일시": "date",
            "평균기온(°C)": "mean_temp",
            "최고기온(°C)": "max_temp",
            "최저기온(°C)": "min_temp"
        }
        df = df.rename(columns=rename_dict)
        
        # 날짜 타입 변환
        df["date"] = pd.to_datetime(df["date"])
        
        # 필요한 컬럼만 추출
        required_cols = ["station_id", "station_name", "date", "mean_temp", "max_temp", "min_temp"]
        available_cols = [c for c in required_cols if c in df.columns]
        df = df[available_cols].copy()
        
        return df

    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        결측치 처리 로직
        - 온도 데이터의 결측치는 선형 보간(interpolate)을 1차적으로 적용
        """
        logger.info("Handling missing values in temperature data")
        
        # 지점별로 정렬 후 시간에 따른 선형 보간 수행
        df = df.sort_values(by=["station_id", "date"])
        df["mean_temp"] = df.groupby("station_id")["mean_temp"].transform(lambda x: x.interpolate(method="linear"))
        
        return df
    
    def preprocess_and_save(self, file_name: str, output_name: str):
        """
        데이터 로드 -> 전처리 -> 저장 파이프라인
        """
        df = self.load_asos_data(file_name)
        df_clean = self.handle_missing_values(df)
        
        output_path = self.processed_dir / output_name
        # 중간 산출물은 읽고 쓰기 빠른 parquet 활용
        df_clean.to_parquet(output_path, index=False)
        logger.info(f"Processed KMA data saved to {output_path}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("KMALoader 모듈 준비 완료")
