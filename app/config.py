from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    dgraph_host: str = "localhost:9080"
    dgraph_http_host: str = "localhost:8087"
    
    model_config = {"env_file": ".env"}

settings = Settings()