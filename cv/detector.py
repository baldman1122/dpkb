import cv2
import os
import logging
import torch
from ultralytics import YOLO
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Patch torch.load untuk disable weights_only check (PyTorch 2.6+)
_original_torch_load = torch.load
def _patched_torch_load(f, *args, **kwargs):
    if 'weights_only' not in kwargs:
        kwargs['weights_only'] = False
    return _original_torch_load(f, *args, **kwargs)
torch.load = _patched_torch_load


class DetektorPlat:
    """Mendeteksi posisi plat nomor dalam frame menggunakan YOLOv8.

    RF-CV-02: Mendukung model pre-trained maupun fine-tuned.
    Threshold confidence dikonfigurasi via CONFIDENCE_THRESHOLD di .env (default 0.6).
    Area plat diekstrak (crop) dengan padding 5px di setiap sisi.
    """

    def __init__(self, model_path='cv/models/best.pt', threshold=None):
        """Inisialisasi detektor plat.

        Parameter:
            model_path: Path ke file model YOLO (.pt).
            threshold: Ambang confidence (override dari .env jika diberikan).
        """
        if threshold is None:
            threshold = float(os.getenv('CONFIDENCE_THRESHOLD', '0.6'))
        self.threshold = threshold
        self.model = YOLO(model_path)
        logger.info(
            'Detektor plat dimuat: model=%s, threshold=%.2f',
            model_path, self.threshold
        )

    def deteksi(self, frame):
        """Mendeteksi plat nomor dalam frame.

        Parameter:
            frame: Numpy array gambar dari kamera.

        Mengembalikan list of tuple (gambar_plat, confidence).
        List kosong jika tidak ada plat terdeteksi.
        """
        hasil = self.model(frame, conf=self.threshold, verbose=False)
        potongan = []

        for r in hasil:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                # Padding 5px di setiap sisi, dibatasi ukuran frame
                x1 = max(0, x1 - 5)
                y1 = max(0, y1 - 5)
                x2 = min(frame.shape[1], x2 + 5)
                y2 = min(frame.shape[0], y2 + 5)

                gambar_plat = frame[y1:y2, x1:x2]
                conf = float(box.conf[0])
                potongan.append((gambar_plat, conf))

        if potongan:
            logger.debug('Terdeteksi %d plat dalam frame', len(potongan))

        return potongan