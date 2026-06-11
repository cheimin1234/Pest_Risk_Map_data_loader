import geopandas as gpd
import pandas as pd
from pathlib import Path
import yaml
import logging

logger = logging.getLogger(__name__)

class SpatialLoader:
    """
    공간 데이터(격자망, 토지피복도, 임상도 등)를 로드하고 투영체계를 통일하는 클래스
    """
    def __init__(self, config_path: str = "configs/config.yaml"):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        self.raw_dir = Path(self.config["paths"]["data_raw"])
        self.processed_dir = Path(self.config["paths"]["data_processed"])
        self.target_crs = self.config["spatial"]["crs"]
    
    def load_vector_layer(self, file_name: str) -> gpd.GeoDataFrame:
        """
        Shapefile 또는 GeoJSON 파일을 로드하고 목표 CRS(EPSG:5179)로 변환합니다.
        """
        file_path = self.raw_dir / file_name
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
            
        logger.info(f"Loading spatial data from {file_path}")
        # geopandas를 통해 벡터 파일 로드
        gdf = gpd.read_file(file_path)
        
        # CRS 통일
        if gdf.crs != self.target_crs:
            logger.info(f"Reprojecting from {gdf.crs} to {self.target_crs}")
            gdf = gdf.to_crs(self.target_crs)
            
        return gdf

    def preprocess_grid(self, grid_file: str, output_name: str):
        """
        SGIS 격자망 등의 데이터를 읽어와서 CRS 변환 후 GeoParquet으로 저장
        """
        gdf = self.load_vector_layer(grid_file)
        
        # 공간 인덱스를 활용하기 쉽도록 포맷 최적화하여 저장
        output_path = self.processed_dir / output_name
        
        # GeoParquet으로 저장 (geopandas >= 0.11 지원)
        gdf.to_parquet(output_path, index=False)
        logger.info(f"Processed spatial grid saved to {output_path}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("SpatialLoader 모듈 준비 완료")
