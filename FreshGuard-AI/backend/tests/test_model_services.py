import pickle
from zipfile import ZipFile

import numpy as np
import torch
from PIL import Image
from torch import Tensor, nn

from services import model1_service
from services import inspection_service
from services.model_manager import model_manager


class ProduceModel(nn.Module):
    def forward(self, image: Tensor) -> Tensor:
        return torch.tensor([[0.0, 4.0, 0.0, 0.0, 0.0, 0.0]])


class LowConfidenceProduceModel(nn.Module):
    def forward(self, image: Tensor) -> Tensor:
        return torch.zeros((1, 6))


def test_produce_inspection_uses_classifier_output(tmp_path, monkeypatch):
    image_path = tmp_path / 'produce.png'
    Image.new('RGB', (32, 32), 'green').save(image_path)
    monkeypatch.setattr(model_manager, 'produce_model', ProduceModel())
    monkeypatch.setattr(model_manager, 'produce_classes', [
        'freshapples', 'freshbanana', 'freshoranges', 'rottenapples', 'rottenbanana', 'rottenoranges',
    ])

    result = model1_service.predict(image_path)

    assert result['product'] == 'Banana'
    assert result['condition'] == 'Fresh'
    assert result['decision'] == 'ACCEPT'


def test_low_confidence_produce_inspection_requires_review(tmp_path, monkeypatch):
    image_path = tmp_path / 'produce.png'
    Image.new('RGB', (32, 32), 'green').save(image_path)
    monkeypatch.setattr(model_manager, 'produce_model', LowConfidenceProduceModel())
    monkeypatch.setattr(model_manager, 'produce_classes', [
        'freshapples', 'freshbanana', 'freshoranges', 'rottenapples', 'rottenbanana', 'rottenoranges',
    ])

    result = model1_service.predict(image_path)

    assert result['condition'] == 'Fresh'
    assert result['decision'] == 'REVIEW'


def test_inspection_service_uses_produce_classifier(tmp_path, monkeypatch):
    image_path = tmp_path / 'image.png'
    monkeypatch.setattr(inspection_service, 'predict_freshness', lambda _: {'model': 'produce'})

    assert inspection_service.inspect_image(image_path) == {'model': 'produce'}


def test_load_fruit_checkpoint_reads_numpy_weights_from_zip(tmp_path):
    checkpoint_path = tmp_path / 'sample.pt'
    expected = {
        'class_names': [
            'freshapples', 'freshbanana', 'freshoranges',
            'rottenapples', 'rottenbanana', 'rottenoranges',
        ],
        'state_dict': [np.array([[1.0, 2.0]], dtype=np.float32)],
    }
    with ZipFile(checkpoint_path, 'w') as archive:
        archive.writestr('sample/data.pkl', pickle.dumps(expected, protocol=4))

    loaded = model1_service.load_fruit_checkpoint(checkpoint_path)

    assert loaded['class_names'] == expected['class_names']
    assert np.array_equal(loaded['state_dict'][0], expected['state_dict'][0])
