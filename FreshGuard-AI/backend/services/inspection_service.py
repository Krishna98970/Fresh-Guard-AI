from pathlib import Path

from services.model1_service import predict as predict_freshness


def inspect_image(image_path: Path) -> dict[str, object]:
    return predict_freshness(image_path)
