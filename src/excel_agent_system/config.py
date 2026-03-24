from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(slots=True)
class AppConfig:
    project_name: str = "Excel Agent System"
    data_dir: Path = Path("data")
    uploads_dir: Path = Path("data/uploads")
    outputs_dir: Path = Path("data/outputs")

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            project_name=os.getenv("APP_NAME", "Excel Agent System"),
            data_dir=Path(os.getenv("APP_DATA_DIR", "data")),
            uploads_dir=Path(os.getenv("APP_UPLOADS_DIR", "data/uploads")),
            outputs_dir=Path(os.getenv("APP_OUTPUTS_DIR", "data/outputs")),
        )


def ensure_directories(config: AppConfig) -> None:
    config.data_dir.mkdir(parents=True, exist_ok=True)
    config.uploads_dir.mkdir(parents=True, exist_ok=True)
    config.outputs_dir.mkdir(parents=True, exist_ok=True)

