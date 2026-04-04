# 🚗 LPR MVP — License Plate Recognition & Vehicle Classification
## Development Guide: From Zero to Working Prototype

> **Scope MVP**: Sistem mampu mengidentifikasi **jenis kendaraan bermotor (roda 2/3/4/6+)**
> dan **membaca nomor plat kendaraan** melalui CCTV yang menghadap ke depan kendaraan
> di area gerbang parkir.

---

## 📋 Table of Contents

1. [Definisi Problem & Constraint MVP](#1-definisi-problem--constraint-mvp)
2. [Arsitektur Pipeline MVP](#2-arsitektur-pipeline-mvp)
3. [Setup Environment](#3-setup-environment)
4. [Struktur Proyek](#4-struktur-proyek)
5. [Phase 1: Vehicle Detection & Classification](#5-phase-1-vehicle-detection--classification)
6. [Phase 2: License Plate Detection & OCR](#6-phase-2-license-plate-detection--ocr)
7. [Phase 3: Integrasi Pipeline End-to-End](#7-phase-3-integrasi-pipeline-end-to-end)
8. [Phase 4: Testing & Evaluation](#8-phase-4-testing--evaluation)
9. [Referensi Dataset & Model](#9-referensi-dataset--model)
10. [Troubleshooting & Edge Cases](#10-troubleshooting--edge-cases)

---

## 1. Definisi Problem & Constraint MVP

### 1.1 Problem Statement

Kamera CCTV di gerbang parkir menghadap **frontal** ke arah kendaraan yang masuk.
Dari sudut pandang ini:
- ❌ **TIDAK BISA** menghitung jumlah roda secara visual (hanya terlihat depan)
- ✅ **BISA** mengklasifikasi jenis kendaraan berdasarkan **ukuran bounding box**,
  **aspect ratio**, dan **fitur visual frontal** (lebar bodi, tinggi, bentuk depan)
- ✅ **BISA** mendeteksi dan membaca plat nomor yang ada di depan kendaraan

### 1.2 Klasifikasi Kendaraan (Berdasarkan Roda)

| Kategori Output | Contoh Kendaraan | Ciri Visual Frontal |
|---|---|---|
| **Roda 2** | Motor, Skuter | Sempit, tinggi, aspect ratio H/W > 1.3 |
| **Roda 3** | Bajaj, Motor Roda 3 | Lebar sedang, asimetris |
| **Roda 4** | Mobil, SUV, Pickup | Lebar, simetris, H/W ≈ 0.7–1.2 |
| **Roda 6+** | Truk, Bus | Sangat lebar & tinggi, H/W < 0.8, dominan frame |

### 1.3 Strategi Klasifikasi: 2-Layer Approach

Karena front-view tidak menampilkan roda, kita gunakan **2 layer**:

```
Layer 1: YOLOv8 Object Detection
         → Deteksi & klasifikasi awal (car, motorcycle, bus, truck)

Layer 2: Size Heuristic Post-Processing
         → Gunakan bounding box width, height, aspect ratio
         → Mapping ke kategori roda (2/3/4/6+)
         → Kalibrasi per kamera (jarak & FOV berbeda)
```

### 1.4 MVP Success Criteria

| Metrik | Target |
|---|---|
| Vehicle Detection Accuracy | ≥ 90% mAP50 |
| Vehicle Classification (roda) | ≥ 85% accuracy |
| Plate Detection Rate | ≥ 85% |
| Plate OCR Accuracy | ≥ 80% (karakter benar) |
| End-to-End Latency | < 2 detik per frame |
| Test Condition | Siang hari, cuaca cerah, plat bersih |

---

## 2. Arsitektur Pipeline MVP

```
CCTV (Front-View)
     │
     ▼
┌─────────────────────┐
│  1. FRAME CAPTURE    │  OpenCV VideoCapture (RTSP/USB/file)
│     └─ 1080p input   │
└─────────┬───────────┘
          │
          ▼
┌─────────────────────┐
│  2. PREPROCESSING    │
│     ├─ Resize 640px  │  Standar input YOLOv8
│     ├─ Color norm    │  Histogram equalization jika gelap
│     └─ Denoise       │  Bilateral filter jika noisy
└─────────┬───────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────┐
│  3. VEHICLE DETECTION + CLASSIFICATION  (YOLOv8)        │
│                                                         │
│  Input:  Frame 640x640                                  │
│  Output: Bounding boxes + class (car/motorcycle/truck)  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐   │
│  │  Post-Process: Size Heuristic                    │   │
│  │                                                  │   │
│  │  bbox_width / frame_width = relative_width       │   │
│  │                                                  │   │
│  │  IF class=motorcycle         → Roda 2            │   │
│  │  IF class=car AND rw < 0.35  → Roda 4            │   │
│  │  IF class=truck OR rw > 0.50 → Roda 6+           │   │
│  │  IF class=car AND rw > 0.45  → Re-check → Roda 6+│  │
│  │  ELSE → Fallback: manual / low confidence flag   │   │
│  └──────────────────────────────────────────────────┘   │
└─────────┬───────────────────────────────────────────────┘
          │ vehicle_crops[]
          ▼
┌─────────────────────────────────────────────────────────┐
│  4. PLATE DETECTION  (YOLOv8 Custom / pretrained)       │
│                                                         │
│  Input:  Cropped vehicle image                          │
│  Output: Plate bounding box                             │
└─────────┬───────────────────────────────────────────────┘
          │ plate_crop
          ▼
┌─────────────────────────────────────────────────────────┐
│  5. PLATE PREPROCESSING                                 │
│     ├─ Deskew (perspective correction)                  │
│     ├─ Grayscale + CLAHE                                │
│     ├─ Sharpening                                       │
│     └─ Adaptive binarization                            │
└─────────┬───────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────┐
│  6. OCR  (EasyOCR → Prototype / PaddleOCR → Production) │
│                                                         │
│  Input:  Preprocessed plate image                       │
│  Output: Raw text → "B 1234 ABC"                        │
└─────────┬───────────────────────────────────────────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────┐
│  7. POST-PROCESSING                                     │
│     ├─ Regex validation (format plat Indonesia)         │
│     ├─ Char confusion correction (0↔O, 1↔I, 8↔B)      │
│     └─ Confidence filtering                             │
└─────────┬────────────────────────────────────��──────────┘
          │
          ▼
┌─────────────────────────────────────────────────────────┐
│  8. OUTPUT                                              │
│                                                         │
│  {                                                      │
│    "vehicle_type": "car",                               │
│    "wheel_category": "roda_4",                          │
│    "plate_number": "B 1234 ABC",                        │
│    "confidence": {                                      │
│      "vehicle_detection": 0.95,                         │
│      "plate_detection": 0.91,                           │
│      "ocr": 0.87                                        │
│    },                                                   │
│    "timestamp": "2026-04-04T10:30:00",                  │
│    "frame_path": "captures/frame_001.jpg"               │
│  }                                                      │
└─────────────────────────────────────────────────────────┘
```

---

## 3. Setup Environment

### 3.1 System Requirements (MVP / Development)

| Komponen | Minimum | Recommended |
|---|---|---|
| OS | Ubuntu 20.04+ / Windows 11 | Ubuntu 22.04 |
| Python | 3.10+ | 3.11 |
| GPU | Tidak wajib (CPU ok untuk prototype) | NVIDIA GPU 4GB+ VRAM |
| RAM | 8 GB | 16 GB |
| Storage | 10 GB free | 50 GB (untuk dataset) |
| Camera | Webcam / video file | IP Camera (RTSP) |

### 3.2 Installation

```bash
# 1. Clone project
git clone https://github.com/<your-username>/lpr-mvp.git
cd lpr-mvp

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### 3.3 requirements.txt

```txt
# ─── Core ML ───
ultralytics>=8.2.0          # YOLOv8
easyocr>=1.7.0              # OCR (prototype)
paddlepaddle>=2.6.0         # PaddlePaddle backend
paddleocr>=2.8.0            # PaddleOCR (production)

# ─── Computer Vision ───
opencv-python>=4.9.0
opencv-python-headless>=4.9.0
numpy>=1.24.0
Pillow>=10.0.0

# ─── Utilities ───
pyyaml>=6.0
python-dotenv>=1.0.0
tqdm>=4.66.0
loguru>=0.7.0

# ─── API (optional, untuk demo) ───
fastapi>=0.110.0
uvicorn>=0.29.0
python-multipart>=0.0.9

# ─── Testing ───
pytest>=8.0.0
pytest-cov>=5.0.0
```

---

## 4. Struktur Proyek

```
lpr-mvp/
│
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
│
├── configs/
│   └── pipeline_config.yaml        # Semua threshold & path model
│
├── models/                          # Model weights (git-ignored, download separately)
│   ├── .gitkeep
│   └── README.md                    # Instruksi download model
│
├── data/
│   ├── sample_images/               # Gambar test
│   ├── sample_videos/               # Video test
│   └── calibration/                 # Foto kalibrasi per kamera
│
├── src/
│   ├── __init__.py
│   ├── config.py                    # Config loader
│   │
│   ├── capture/
│   │   ├── __init__.py
│   │   └── frame_grabber.py         # Video/RTSP capture
│   │
│   ├── detection/
│   │   ├── __init__.py
│   │   ├── vehicle_detector.py      # YOLOv8 vehicle detection
│   │   └── plate_detector.py        # YOLOv8 plate detection
│   │
│   ├── classification/
│   │   ├── __init__.py
│   │   └── wheel_classifier.py      # Size heuristic → roda 2/4/6+
│   │
│   ├── ocr/
│   │   ├── __init__.py
│   │   ├── plate_preprocessor.py    # Image preprocessing for OCR
│   │   ├── plate_ocr.py             # EasyOCR / PaddleOCR wrapper
│   │   └── plate_postprocessor.py   # Regex + char correction
│   │
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── lpr_pipeline.py          # Main orchestration
│   │
│   └── utils/
│       ├── __init__.py
│       ├── image_utils.py           # Drawing, cropping helpers
│       ├── logger.py                # Logging setup
│       └── visualizer.py            # Annotated frame output
│
├── scripts/
│   ├── run_image.py                 # Test pada 1 gambar
│   ├── run_video.py                 # Test pada video file
│   ├── run_camera.py                # Test pada live camera
│   ├── calibrate_camera.py          # Kalibrasi size heuristic
│   └── download_models.py           # Download pretrained weights
│
├── tests/
│   ├── test_vehicle_detector.py
│   ├── test_plate_detector.py
│   ├── test_ocr.py
│   ├── test_wheel_classifier.py
│   └── test_pipeline.py
│
├── notebooks/
│   ├── 01_explore_yolov8.ipynb      # Eksplorasi & benchmark model
│   ├── 02_plate_ocr_tuning.ipynb    # Tuning OCR preprocessing
│   └── 03_size_heuristic.ipynb      # Kalibrasi size → wheel mapping
│
└── output/                          # Hasil inference (git-ignored)
    ├── annotated_frames/
    └── logs/
```

---

## 5. Phase 1: Vehicle Detection & Classification

### 5.1 Vehicle Detector

```python
# src/detection/vehicle_detector.py

from ultralytics import YOLO
from dataclasses import dataclass
import numpy as np
from loguru import logger


@dataclass
class VehicleDetection:
    """Hasil deteksi satu kendaraan."""
    bbox: tuple[int, int, int, int]   # x1, y1, x2, y2
    confidence: float
    class_name: str                    # motorcycle, car, bus, truck
    class_id: int
    cropped_image: np.ndarray | None = None


class VehicleDetector:
    """
    Deteksi kendaraan menggunakan YOLOv8 dengan COCO pretrained weights.

    COCO vehicle classes yang relevan:
        2: car
        3: motorcycle
        5: bus
        7: truck
    """

    # COCO class IDs untuk kendaraan
    VEHICLE_CLASSES = {
        2: "car",
        3: "motorcycle",
        5: "bus",
        7: "truck",
    }

    def __init__(self, model_path: str = "yolov8n.pt", confidence: float = 0.5):
        """
        Args:
            model_path: Path ke YOLOv8 weights. Default: yolov8n (nano, tercepat).
                        Untuk akurasi lebih: yolov8s.pt, yolov8m.pt
            confidence: Minimum confidence threshold
        """
        self.model = YOLO(model_path)
        self.confidence = confidence
        logger.info(f"VehicleDetector loaded: {model_path} (conf={confidence})")

    def detect(self, frame: np.ndarray) -> list[VehicleDetection]:
        """
        Deteksi semua kendaraan dalam frame.

        Args:
            frame: BGR image dari OpenCV

        Returns:
            List of VehicleDetection
        """
        results = self.model(
            frame,
            conf=self.confidence,
            classes=list(self.VEHICLE_CLASSES.keys()),
            verbose=False,
        )

        detections = []
        for result in results:
            for box in result.boxes:
                class_id = int(box.cls[0])
                x1, y1, x2, y2 = map(int, box.xyxy[0])

                # Crop kendaraan dari frame
                crop = frame[y1:y2, x1:x2].copy()

                detections.append(VehicleDetection(
                    bbox=(x1, y1, x2, y2),
                    confidence=float(box.conf[0]),
                    class_name=self.VEHICLE_CLASSES[class_id],
                    class_id=class_id,
                    cropped_image=crop,
                ))

        logger.debug(f"Detected {len(detections)} vehicles")
        return detections
```

### 5.2 Wheel Classifier (Size Heuristic)

```python
# src/classification/wheel_classifier.py

from dataclasses import dataclass
from loguru import logger


@dataclass
class WheelClassification:
    """Hasil klasifikasi jumlah roda."""
    category: str          # "roda_2", "roda_3", "roda_4", "roda_6+"
    wheel_count: int       # 2, 3, 4, 6
    yolo_class: str        # Original YOLO class
    method: str            # "yolo_direct" atau "size_heuristic"
    confidence: float


class WheelClassifier:
    """
    Klasifikasi jumlah roda berdasarkan:
    1. YOLO class prediction (primary)
    2. Bounding box size relative to frame (secondary heuristic)

    PENTING: Heuristic ini HARUS dikalibrasi per kamera karena
    ukuran bounding box tergantung pada jarak kamera dan FOV.
    Gunakan scripts/calibrate_camera.py untuk kalibrasi.
    """

    # Default thresholds (relative width = bbox_width / frame_width)
    # ─── HARUS DIKALIBRASI PER KAMERA ───
    DEFAULT_THRESHOLDS = {
        "motorcycle_max_rw": 0.20,       # Motor: relative width < 20%
        "car_min_rw": 0.15,              # Mobil: relative width 15-45%
        "car_max_rw": 0.45,
        "large_vehicle_min_rw": 0.40,    # Truk/Bus: relative width > 40%
        "motorcycle_min_aspect": 1.2,    # Motor: tinggi > lebar (H/W > 1.2)
        "car_max_aspect": 1.3,           # Mobil: H/W antara 0.6-1.3
    }

    # Mapping YOLO class → default wheel category
    YOLO_TO_WHEELS = {
        "motorcycle": ("roda_2", 2),
        "car": ("roda_4", 4),
        "bus": ("roda_6+", 6),
        "truck": ("roda_6+", 6),
    }

    def __init__(self, thresholds: dict | None = None):
        """
        Args:
            thresholds: Custom thresholds dari kalibrasi kamera.
                        Jika None, gunakan default.
        """
        self.thresholds = thresholds or self.DEFAULT_THRESHOLDS
        logger.info("WheelClassifier initialized with thresholds: "
                     f"{self.thresholds}")

    def classify(
        self,
        yolo_class: str,
        bbox: tuple[int, int, int, int],
        frame_width: int,
        frame_height: int,
        yolo_confidence: float,
    ) -> WheelClassification:
        """
        Klasifikasi kendaraan ke kategori roda.

        Args:
            yolo_class: Prediksi class dari YOLO ("car", "motorcycle", etc.)
            bbox: (x1, y1, x2, y2) bounding box
            frame_width: Lebar frame asli
            frame_height: Tinggi frame asli
            yolo_confidence: Confidence score dari YOLO

        Returns:
            WheelClassification
        """
        x1, y1, x2, y2 = bbox
        bbox_width = x2 - x1
        bbox_height = y2 - y1

        # Hitung metrik ukuran
        relative_width = bbox_width / frame_width     # 0.0 - 1.0
        relative_height = bbox_height / frame_height
        aspect_ratio = bbox_height / max(bbox_width, 1)  # H/W ratio

        logger.debug(
            f"Vehicle metrics: class={yolo_class}, "
            f"rw={relative_width:.3f}, rh={relative_height:.3f}, "
            f"aspect={aspect_ratio:.2f}"
        )

        # ─── LAYER 1: YOLO class confidence tinggi → langsung map ───
        if yolo_confidence > 0.75:
            category, wheels = self.YOLO_TO_WHEELS.get(
                yolo_class, ("roda_4", 4)
            )
            return WheelClassification(
                category=category,
                wheel_count=wheels,
                yolo_class=yolo_class,
                method="yolo_direct",
                confidence=yolo_confidence,
            )

        # ─── LAYER 2: Size heuristic (untuk confidence rendah) ───
        t = self.thresholds

        # Check: Apakah ini motor? (sempit + tinggi)
        if (relative_width < t["motorcycle_max_rw"]
                and aspect_ratio > t["motorcycle_min_aspect"]):
            return WheelClassification(
                category="roda_2",
                wheel_count=2,
                yolo_class=yolo_class,
                method="size_heuristic",
                confidence=min(yolo_confidence + 0.1, 1.0),
            )

        # Check: Apakah ini kendaraan besar? (sangat lebar)
        if relative_width > t["large_vehicle_min_rw"]:
            return WheelClassification(
                category="roda_6+",
                wheel_count=6,
                yolo_class=yolo_class,
                method="size_heuristic",
                confidence=min(yolo_confidence + 0.05, 1.0),
            )

        # Default: Mobil (roda 4)
        if (t["car_min_rw"] <= relative_width <= t["car_max_rw"]
                and aspect_ratio < t["car_max_aspect"]):
            return WheelClassification(
                category="roda_4",
                wheel_count=4,
                yolo_class=yolo_class,
                method="size_heuristic",
                confidence=yolo_confidence,
            )

        # Fallback
        category, wheels = self.YOLO_TO_WHEELS.get(
            yolo_class, ("roda_4", 4)
        )
        return WheelClassification(
            category=category,
            wheel_count=wheels,
            yolo_class=yolo_class,
            method="fallback",
            confidence=yolo_confidence * 0.8,  # Penalti confidence
        )


    @staticmethod
    def calibration_guide() -> str:
        """Panduan kalibrasi threshold per kamera."""
        return """
        ╔══════════════════════════════════════════════════════════════╗
        ║              PANDUAN KALIBRASI SIZE HEURISTIC               ║
        ╠══════════════════════════════════════════════════════════════╣
        ║                                                            ║
        ║  1. Letakkan kamera di posisi final (gerbang parkir)       ║
        ║  2. Minta 1 motor lewat → catat bbox width / frame width   ║
        ║  3. Minta 1 mobil lewat → catat bbox width / frame width   ║
        ║  4. Minta 1 truk lewat  → catat bbox width / frame width   ║
        ║  5. Ulangi 5-10x per jenis untuk rata-rata                 ║
        ║  6. Update thresholds di configs/pipeline_config.yaml      ║
        ║                                                            ║
        ║  Jalankan: python scripts/calibrate_camera.py              ║
        ║                                                            ║
        ╚══════════════════════════════════════════════════════════════╝
        """
```

---

## 6. Phase 2: License Plate Detection & OCR

### 6.1 Plate Detector

```python
# src/detection/plate_detector.py

from ultralytics import YOLO
from dataclasses import dataclass
import numpy as np
from loguru import logger


@dataclass
class PlateDetection:
    """Hasil deteksi plat nomor."""
    bbox: tuple[int, int, int, int]
    confidence: float
    cropped_image: np.ndarray | None = None


class PlateDetector:
    """
    Deteksi plat nomor kendaraan menggunakan YOLOv8.

    Untuk MVP, ada 2 opsi:
    1. Pretrained: Gunakan model dari Roboflow/HuggingFace yang sudah
       di-train pada dataset plat nomor
    2. Custom: Train sendiri dengan dataset plat Indonesia

    Lihat notebooks/01_explore_yolov8.ipynb untuk panduan training.
    """

    def __init__(
        self,
        model_path: str = "models/plate_detector.pt",
        confidence: float = 0.4,
    ):
        self.model = YOLO(model_path)
        self.confidence = confidence
        logger.info(f"PlateDetector loaded: {model_path}")

    def detect(
        self, vehicle_image: np.ndarray
    ) -> PlateDetection | None:
        """
        Deteksi plat nomor dalam crop kendaraan.

        Args:
            vehicle_image: Cropped image kendaraan dari VehicleDetector

        Returns:
            PlateDetection dengan confidence tertinggi, atau None
        """
        results = self.model(
            vehicle_image,
            conf=self.confidence,
            verbose=False,
        )

        best = None
        best_conf = 0.0

        for result in results:
            for box in result.boxes:
                conf = float(box.conf[0])
                if conf > best_conf:
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    best_conf = conf
                    best = PlateDetection(
                        bbox=(x1, y1, x2, y2),
                        confidence=conf,
                        cropped_image=vehicle_image[y1:y2, x1:x2].copy(),
                    )

        if best:
            logger.debug(f"Plate detected: conf={best.confidence:.3f}")
        else:
            logger.debug("No plate detected")

        return best
```

### 6.2 Plate Preprocessor

```python
# src/ocr/plate_preprocessor.py

import cv2
import numpy as np
from loguru import logger


class PlatePreprocessor:
    """
    Preprocessing image plat nomor sebelum OCR.

    Pipeline:
    1. Resize ke ukuran standar
    2. Deskew (koreksi rotasi)
    3. Grayscale conversion
    4. CLAHE (Contrast Limited Adaptive Histogram Equalization)
    5. Bilateral denoise
    6. Sharpening
    7. Adaptive binarization

    Setiap step bisa di-toggle via config untuk eksperimen.
    """

    def __init__(
        self,
        target_width: int = 300,
        target_height: int = 80,
        enable_deskew: bool = True,
        enable_denoise: bool = True,
        enable_sharpen: bool = True,
        enable_binarize: bool = True,
    ):
        self.target_width = target_width
        self.target_height = target_height
        self.enable_deskew = enable_deskew
        self.enable_denoise = enable_denoise
        self.enable_sharpen = enable_sharpen
        self.enable_binarize = enable_binarize

    def process(self, plate_image: np.ndarray) -> np.ndarray:
        """
        Full preprocessing pipeline.

        Args:
            plate_image: BGR image crop plat nomor

        Returns:
            Processed grayscale image siap untuk OCR
        """
        img = plate_image.copy()

        # Step 1: Deskew
        if self.enable_deskew:
            img = self._deskew(img)

        # Step 2: Resize
        img = cv2.resize(img, (self.target_width, self.target_height))

        # Step 3: Grayscale
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img

        # Step 4: CLAHE (adaptive contrast enhancement)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(gray)

        # Step 5: Denoise
        if self.enable_denoise:
            enhanced = cv2.bilateralFilter(enhanced, 11, 17, 17)

        # Step 6: Sharpen
        if self.enable_sharpen:
            kernel = np.array([[-1, -1, -1],
                               [-1,  9, -1],
                               [-1, -1, -1]])
            enhanced = cv2.filter2D(enhanced, -1, kernel)

        # Step 7: Binarize
        if self.enable_binarize:
            enhanced = cv2.adaptiveThreshold(
                enhanced, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2,
            )

        return enhanced

    def _deskew(self, image: np.ndarray) -> np.ndarray:
        """Koreksi rotasi/miring pada plat."""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) \
            if len(image.shape) == 3 else image.copy()

        # Deteksi edges
        edges = cv2.Canny(gray, 50, 150)
        lines = cv2.HoughLinesP(
            edges, 1, np.pi / 180,
            threshold=50, minLineLength=50, maxLineGap=10
        )

        if lines is None:
            return image

        # Hitung rata-rata sudut dari garis yang terdeteksi
        angles = []
        for line in lines:
            x1, y1, x2, y2 = line[0]
            angle = np.degrees(np.arctan2(y2 - y1, x2 - x1))
            if abs(angle) < 45:  # Filter garis yang terlalu miring
                angles.append(angle)

        if not angles:
            return image

        median_angle = np.median(angles)

        # Hanya koreksi jika miring signifikan
        if abs(median_angle) < 0.5:
            return image

        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        rotation_matrix = cv2.getRotationMatrix2D(
            center, median_angle, 1.0
        )
        rotated = cv2.warpAffine(
            image, rotation_matrix, (w, h),
            flags=cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_REPLICATE,
        )

        logger.debug(f"Deskewed by {median_angle:.2f}°")
        return rotated
```

### 6.3 Plate OCR Engine

```python
# src/ocr/plate_ocr.py

import numpy as np
from abc import ABC, abstractmethod
from loguru import logger


class BaseOCREngine(ABC):
    """Interface untuk OCR engine — mudah swap antara EasyOCR & PaddleOCR."""

    @abstractmethod
    def recognize(self, image: np.ndarray) -> tuple[str, float]:
        """
        Returns:
            (text, confidence)
        """
        ...


class EasyOCREngine(BaseOCREngine):
    """
    EasyOCR — direkomendasikan untuk PROTOTYPE.
    + Sangat mudah di-setup
    + Cukup akurat untuk test awal
    - Lebih lambat dari PaddleOCR
    """

    def __init__(self, languages: list[str] | None = None):
        import easyocr

        langs = languages or ["en"]
        self.reader = easyocr.Reader(langs, gpu=True)
        logger.info(f"EasyOCR initialized: langs={langs}")

    def recognize(self, image: np.ndarray) -> tuple[str, float]:
        results = self.reader.readtext(image)

        if not results:
            return ("", 0.0)

        # Gabungkan semua teks yang terdeteksi
        texts = []
        confidences = []
        for (bbox, text, conf) in results:
            texts.append(text)
            confidences.append(conf)

        combined_text = " ".join(texts)
        avg_confidence = sum(confidences) / len(confidences)

        return (combined_text, avg_confidence)


class PaddleOCREngine(BaseOCREngine):
    """
    PaddleOCR — direkomendasikan untuk PRODUCTION.
    + Sangat akurat (PP-OCRv4)
    + Cepat
    + Built-in angle classification
    - Install agak lebih kompleks (paddlepaddle dependency)
    """

    def __init__(self, use_gpu: bool = True):
        from paddleocr import PaddleOCR

        self.ocr = PaddleOCR(
            use_angle_cls=True,
            lang="en",            # Plat nomor = alfanumerik Latin
            use_gpu=use_gpu,
            show_log=False,
            det_db_thresh=0.3,
        )
        logger.info(f"PaddleOCR initialized: gpu={use_gpu}")

    def recognize(self, image: np.ndarray) -> tuple[str, float]:
        results = self.ocr.ocr(image, cls=True)

        if not results or not results[0]:
            return ("", 0.0)

        texts = []
        confidences = []
        for line in results[0]:
            text = line[1][0]
            conf = line[1][1]
            texts.append(text)
            confidences.append(conf)

        combined_text = " ".join(texts)
        avg_confidence = sum(confidences) / len(confidences)

        return (combined_text, avg_confidence)


def create_ocr_engine(engine_type: str = "easyocr", **kwargs) -> BaseOCREngine:
    """
    Factory function — pilih OCR engine via config.

    Args:
        engine_type: "easyocr" atau "paddleocr"
    """
    engines = {
        "easyocr": EasyOCREngine,
        "paddleocr": PaddleOCREngine,
    }

    if engine_type not in engines:
        raise ValueError(f"Unknown OCR engine: {engine_type}. "
                         f"Choose from: {list(engines.keys())}")

    return engines[engine_type](**kwargs)
```

### 6.4 Plate Post-Processor

```python
# src/ocr/plate_postprocessor.py

import re
from dataclasses import dataclass
from loguru import logger


@dataclass
class PlateOCRResult:
    """Hasil final OCR plat nomor."""
    raw_text: str              # Langsung dari OCR engine
    cleaned_text: str          # Setelah cleaning & correction
    confidence: float
    is_valid_format: bool      # Lolos regex validasi format plat Indo


class PlatePostProcessor:
    """
    Post-processing hasil OCR plat nomor Indonesia.

    Format plat Indonesia:
    ┌──────────────────────────────────────────────────────┐
    │  [PREFIX 1-2 huruf] [ANGKA 1-4 digit] [SUFFIX 0-3]  │
    │                                                      │
    │  Contoh: B 1234 ABC                                  │
    │          D 12 A                                      │
    │          AB 1234 CD                                  │
    │          DK 9876 BUI                                 │
    └──────────────────────────────────────────────────────┘

    PREFIX = kode wilayah (B=Jakarta, D=Bandung, dll.)
    ANGKA  = nomor registrasi
    SUFFIX = kode seri
    """

    PLATE_PATTERNS = [
        r'^[A-Z]{1,2}\s?\d{1,4}\s?[A-Z]{0,3}$',
    ]

    # Character confusion: mana yang sering salah dibaca OCR
    # Posisi HURUF: digit mirip → koreksi ke huruf
    DIGIT_TO_ALPHA = {
        '0': 'O', '1': 'I', '5': 'S',
        '8': 'B', '6': 'G', '2': 'Z',
    }
    # Posisi ANGKA: huruf mirip → koreksi ke digit
    ALPHA_TO_DIGIT = {
        'O': '0', 'I': '1', 'S': '5',
        'B': '8', 'G': '6', 'Z': '2',
    }

    def process(self, raw_text: str, ocr_confidence: float) -> PlateOCRResult:
        """
        Full post-processing pipeline.

        Args:
            raw_text: Raw string dari OCR engine
            ocr_confidence: Confidence dari OCR engine

        Returns:
            PlateOCRResult dengan teks yang sudah dikoreksi
        """
        # Step 1: Basic cleaning
        text = raw_text.upper().strip()
        text = re.sub(r'[^A-Z0-9\s]', '', text)   # Hapus non-alfanumerik
        text = re.sub(r'\s+', ' ', text).strip()    # Normalize spasi

        # Step 2: Positional character correction
        cleaned = self._correct_by_position(text)

        # Step 3: Validate format
        is_valid = self._validate_format(cleaned)

        result = PlateOCRResult(
            raw_text=raw_text,
            cleaned_text=cleaned,
            confidence=ocr_confidence,
            is_valid_format=is_valid,
        )

        logger.debug(
            f"OCR Post-process: '{raw_text}' → '{cleaned}' "
            f"(valid={is_valid}, conf={ocr_confidence:.3f})"
        )

        return result

    def _correct_by_position(self, text: str) -> str:
        """
        Koreksi karakter berdasarkan posisi dalam format plat Indonesia.

        Logika:
        - Part 0 (PREFIX): harus huruf → koreksi digit ke huruf
        - Part 1 (ANGKA): harus digit → koreksi huruf ke digit
        - Part 2 (SUFFIX): harus huruf → koreksi digit ke huruf
        """
        parts = text.split()
        if len(parts) < 2:
            return text

        corrected = []
        for i, part in enumerate(parts):
            if i == 0:
                # PREFIX: force letters
                corrected.append(
                    ''.join(self.DIGIT_TO_ALPHA.get(c, c) for c in part)
                )
            elif i == 1:
                # ANGKA: force digits
                corrected.append(
                    ''.join(self.ALPHA_TO_DIGIT.get(c, c) for c in part)
                )
            elif i == 2:
                # SUFFIX: force letters
                corrected.append(
                    ''.join(self.DIGIT_TO_ALPHA.get(c, c) for c in part)
                )
            else:
                corrected.append(part)

        return ' '.join(corrected)

    def _validate_format(self, text: str) -> bool:
        """Cek apakah teks sesuai format plat nomor Indonesia."""
        return any(
            re.match(pattern, text)
            for pattern in self.PLATE_PATTERNS
        )
```

---

## 7. Phase 3: Integrasi Pipeline End-to-End

### 7.1 Config

```yaml
# configs/pipeline_config.yaml

# ─── Camera ───
camera:
  source: "data/sample_videos/parking_gate.mp4"   # Ganti dgn RTSP URL untuk live
  # source: "rtsp://admin:password@192.168.1.100:554/stream1"
  frame_width: 1920
  frame_height: 1080

# ─── Models ───
models:
  vehicle_detector:
    path: "yolov8n.pt"          # Prototype: nano. Production: yolov8m.pt
    confidence: 0.5
  plate_detector:
    path: "models/plate_detector.pt"
    confidence: 0.4

# ─── OCR ───
ocr:
  engine: "easyocr"              # "easyocr" (prototype) atau "paddleocr" (production)
  min_confidence: 0.5

# ─── Wheel Classification ───
classification:
  # Kalibrasi per kamera — jalankan scripts/calibrate_camera.py
  thresholds:
    motorcycle_max_rw: 0.20
    car_min_rw: 0.15
    car_max_rw: 0.45
    large_vehicle_min_rw: 0.40
    motorcycle_min_aspect: 1.2
    car_max_aspect: 1.3

# ─── Output ───
output:
  save_annotated_frames: true
  save_dir: "output/annotated_frames"
  log_dir: "output/logs"
```

### 7.2 Main Pipeline

```python
# src/pipeline/lpr_pipeline.py

import cv2
import time
import numpy as np
from dataclasses import dataclass, field
from loguru import logger

from src.detection.vehicle_detector import VehicleDetector, VehicleDetection
from src.detection.plate_detector import PlateDetector
from src.classification.wheel_classifier import WheelClassifier, WheelClassification
from src.ocr.plate_preprocessor import PlatePreprocessor
from src.ocr.plate_ocr import create_ocr_engine, BaseOCREngine
from src.ocr.plate_postprocessor import PlatePostProcessor, PlateOCRResult


@dataclass
class LPRResult:
    """Hasil lengkap dari satu deteksi kendaraan."""
    # Vehicle info
    vehicle_type: str              # "car", "motorcycle", "truck", "bus"
    wheel_category: str            # "roda_2", "roda_4", "roda_6+"
    wheel_count: int
    vehicle_confidence: float
    vehicle_bbox: tuple[int, int, int, int]

    # Plate info
    plate_number: str              # "B 1234 ABC" atau "" jika tidak terdeteksi
    plate_raw_text: str
    plate_confidence: float
    plate_valid_format: bool
    plate_bbox: tuple[int, int, int, int] | None = None

    # Meta
    timestamp: float = field(default_factory=time.time)
    processing_time_ms: float = 0.0


class LPRPipeline:
    """
    Pipeline utama License Plate Recognition MVP.

    Mengorkestrasi seluruh komponen:
    Frame → Vehicle Detection → Wheel Classification →
    Plate Detection → Preprocessing → OCR → Post-processing → Result
    """

    def __init__(self, config: dict):
        self.config = config

        # Initialize semua komponen
        logger.info("═" * 60)
        logger.info("  Initializing LPR Pipeline")
        logger.info("═" * 60)

        self.vehicle_detector = VehicleDetector(
            model_path=config["models"]["vehicle_detector"]["path"],
            confidence=config["models"]["vehicle_detector"]["confidence"],
        )

        self.plate_detector = PlateDetector(
            model_path=config["models"]["plate_detector"]["path"],
            confidence=config["models"]["plate_detector"]["confidence"],
        )

        self.wheel_classifier = WheelClassifier(
            thresholds=config.get("classification", {}).get("thresholds"),
        )

        self.plate_preprocessor = PlatePreprocessor()

        self.ocr_engine: BaseOCREngine = create_ocr_engine(
            engine_type=config["ocr"]["engine"],
        )

        self.plate_postprocessor = PlatePostProcessor()

        self.min_ocr_confidence = config["ocr"]["min_confidence"]

        logger.info("═" * 60)
        logger.info("  LPR Pipeline ready!")
        logger.info("═" * 60)

    def process_frame(self, frame: np.ndarray) -> list[LPRResult]:
        """
        Proses satu frame dan kembalikan semua kendaraan yang terdeteksi.

        Args:
            frame: BGR image dari kamera

        Returns:
            List of LPRResult, satu per kendaraan terdeteksi
        """
        start_time = time.time()
        frame_h, frame_w = frame.shape[:2]
        results = []

        # ═══ STEP 1: Detect vehicles ═══
        vehicles = self.vehicle_detector.detect(frame)

        if not vehicles:
            logger.debug("No vehicles detected in frame")
            return []

        for vehicle in vehicles:
            result = self._process_single_vehicle(
                vehicle, frame_w, frame_h
            )
            if result:
                elapsed = (time.time() - start_time) * 1000
                result.processing_time_ms = elapsed
                results.append(result)

        total_time = (time.time() - start_time) * 1000
        logger.info(
            f"Frame processed: {len(results)} vehicles detected "
            f"in {total_time:.1f}ms"
        )

        return results

    def _process_single_vehicle(
        self,
        vehicle: VehicleDetection,
        frame_w: int,
        frame_h: int,
    ) -> LPRResult | None:
        """Proses satu kendaraan: classify + detect plate + OCR."""

        # ═══ STEP 2: Classify wheel category ═══
        wheel_class = self.wheel_classifier.classify(
            yolo_class=vehicle.class_name,
            bbox=vehicle.bbox,
            frame_width=frame_w,
            frame_height=frame_h,
            yolo_confidence=vehicle.confidence,
        )

        # ═══ STEP 3: Detect license plate ═══
        plate_number = ""
        plate_raw = ""
        plate_confidence = 0.0
        plate_valid = False
        plate_bbox = None

        if vehicle.cropped_image is not None and vehicle.cropped_image.size > 0:
            plate_det = self.plate_detector.detect(vehicle.cropped_image)

            if plate_det and plate_det.cropped_image is not None:
                plate_bbox = plate_det.bbox

                # ═══ STEP 4: Preprocess plate image ═══
                processed_plate = self.plate_preprocessor.process(
                    plate_det.cropped_image
                )

                # ═══ STEP 5: OCR ═══
                raw_text, ocr_conf = self.ocr_engine.recognize(
                    processed_plate
                )

                # ═══ STEP 6: Post-process OCR ═══
                if ocr_conf >= self.min_ocr_confidence:
                    ocr_result = self.plate_postprocessor.process(
                        raw_text, ocr_conf
                    )
                    plate_number = ocr_result.cleaned_text
                    plate_raw = ocr_result.raw_text
                    plate_confidence = ocr_result.confidence
                    plate_valid = ocr_result.is_valid_format

        return LPRResult(
            vehicle_type=vehicle.class_name,
            wheel_category=wheel_class.category,
            wheel_count=wheel_class.wheel_count,
            vehicle_confidence=vehicle.confidence,
            vehicle_bbox=vehicle.bbox,
            plate_number=plate_number,
            plate_raw_text=plate_raw,
            plate_confidence=plate_confidence,
            plate_valid_format=plate_valid,
            plate_bbox=plate_bbox,
        )
```

### 7.3 Visualizer (Annotated Output)

```python
# src/utils/visualizer.py

import cv2
import numpy as np
from src.pipeline.lpr_pipeline import LPRResult


# Warna per kategori roda
WHEEL_COLORS = {
    "roda_2":  (0, 255, 255),   # Yellow
    "roda_3":  (0, 165, 255),   # Orange
    "roda_4":  (0, 255, 0),     # Green
    "roda_6+": (0, 0, 255),     # Red
}


def draw_results(
    frame: np.ndarray,
    results: list[LPRResult],
) -> np.ndarray:
    """
    Gambar bounding box dan label pada frame.

    Args:
        frame: Original BGR frame
        results: List of LPRResult dari pipeline

    Returns:
        Annotated frame
    """
    annotated = frame.copy()

    for r in results:
        color = WHEEL_COLORS.get(r.wheel_category, (255, 255, 255))
        x1, y1, x2, y2 = r.vehicle_bbox

        # Draw vehicle bounding box
        cv2.rectangle(annotated, (x1, y1), (x2, y2), color, 2)

        # Label: vehicle type + wheel category
        label_vehicle = (
            f"{r.vehicle_type} | {r.wheel_category} "
            f"({r.vehicle_confidence:.0%})"
        )
        _draw_label(annotated, label_vehicle, x1, y1 - 10, color)

        # Label: plate number (jika terdeteksi)
        if r.plate_number:
            plate_label = (
                f"PLAT: {r.plate_number} ({r.plate_confidence:.0%})"
                + (" ✓" if r.plate_valid_format else " ✗")
            )
            _draw_label(annotated, plate_label, x1, y2 + 25, (255, 255, 255))

            # Draw plate bbox (relative to vehicle crop)
            if r.plate_bbox:
                px1, py1, px2, py2 = r.plate_bbox
                # Convert to frame coordinates
                cv2.rectangle(
                    annotated,
                    (x1 + px1, y1 + py1),
                    (x1 + px2, y1 + py2),
                    (255, 0, 255), 2,  # Magenta
                )

    return annotated


def _draw_label(
    img: np.ndarray,
    text: str,
    x: int,
    y: int,
    color: tuple[int, int, int],
):
    """Draw text with background rectangle."""
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.6
    thickness = 2

    (tw, th), baseline = cv2.getTextSize(text, font, scale, thickness)

    cv2.rectangle(img, (x, y - th - 5), (x + tw, y + 5), color, -1)
    cv2.putText(
        img, text, (x, y),
        font, scale, (0, 0, 0), thickness,
    )
```

### 7.4 Run Scripts

```python
# scripts/run_image.py
"""Test pipeline pada satu gambar."""

import cv2
import sys
import yaml
from pathlib import Path
from loguru import logger

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.lpr_pipeline import LPRPipeline
from src.utils.visualizer import draw_results


def main():
    # Load config
    with open("configs/pipeline_config.yaml") as f:
        config = yaml.safe_load(f)

    # Initialize pipeline
    pipeline = LPRPipeline(config)

    # Load test image
    image_path = sys.argv[1] if len(sys.argv) > 1 else "data/sample_images/test_01.jpg"
    frame = cv2.imread(image_path)

    if frame is None:
        logger.error(f"Cannot read image: {image_path}")
        return

    # Process
    results = pipeline.process_frame(frame)

    # Print results
    print("\n" + "=" * 70)
    print(f"  RESULTS: {image_path}")
    print("=" * 70)

    for i, r in enumerate(results):
        print(f"\n  Vehicle #{i+1}:")
        print(f"    Type         : {r.vehicle_type}")
        print(f"    Wheel Cat.   : {r.wheel_category} ({r.wheel_count} roda)")
        print(f"    Confidence   : {r.vehicle_confidence:.1%}")
        print(f"    Plate Number : {r.plate_number or '(not detected)'}")
        print(f"    Plate Conf.  : {r.plate_confidence:.1%}")
        print(f"    Valid Format : {'✓' if r.plate_valid_format else '✗'}")
        print(f"    Time         : {r.processing_time_ms:.1f}ms")

    print("\n" + "=" * 70)

    # Save annotated frame
    annotated = draw_results(frame, results)
    output_path = "output/annotated_frames/result.jpg"
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(output_path, annotated)
    logger.info(f"Saved annotated frame: {output_path}")

    # Show (optional)
    cv2.imshow("LPR Result", annotated)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
```

```python
# scripts/run_video.py
"""Test pipeline pada video file atau live camera stream."""

import cv2
import sys
import yaml
import time
from pathlib import Path
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.lpr_pipeline import LPRPipeline
from src.utils.visualizer import draw_results


def main():
    with open("configs/pipeline_config.yaml") as f:
        config = yaml.safe_load(f)

    pipeline = LPRPipeline(config)

    # Video source: file path, RTSP URL, atau 0 untuk webcam
    source = sys.argv[1] if len(sys.argv) > 1 else config["camera"]["source"]

    # Jika source adalah "0", convert ke integer (webcam)
    if source == "0":
        source = 0

    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        logger.error(f"Cannot open video source: {source}")
        return

    fps_counter = 0
    fps_time = time.time()
    display_fps = 0.0

    logger.info(f"Processing video: {source}")
    logger.info("Press 'q' to quit, 's' to save current frame")

    frame_count = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            logger.info("End of video stream")
            break

        frame_count += 1

        # Skip frames untuk performa (proses setiap 3rd frame)
        if frame_count % 3 != 0:
            continue

        # Process frame
        results = pipeline.process_frame(frame)

        # Draw results
        annotated = draw_results(frame, results)

        # FPS counter
        fps_counter += 1
        if time.time() - fps_time >= 1.0:
            display_fps = fps_counter
            fps_counter = 0
            fps_time = time.time()

        cv2.putText(
            annotated,
            f"FPS: {display_fps:.0f} | Vehicles: {len(results)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2,
        )

        # Display
        cv2.imshow("LPR MVP - Live", annotated)

        # Log detections
        for r in results:
            if r.plate_number:
                logger.info(
                    f"[Frame {frame_count}] "
                    f"{r.wheel_category} | {r.vehicle_type} | "
                    f"Plate: {r.plate_number} ({r.plate_confidence:.0%})"
                )

        # Key controls
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q'):
            break
        elif key == ord('s'):
            save_path = f"output/annotated_frames/frame_{frame_count}.jpg"
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(save_path, annotated)
            logger.info(f"Saved: {save_path}")

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
```

### 7.5 Camera Calibration Script

```python
# scripts/calibrate_camera.py
"""
Kalibrasi size heuristic untuk klasifikasi roda.

Cara pakai:
1. Letakkan kamera di posisi final
2. Jalankan script ini
3. Arahkan kendaraan satu per satu melewati kamera
4. Tekan 'm' untuk motor, 'c' untuk mobil, 't' untuk truk
5. Script akan menghitung threshold optimal
6. Copy output ke configs/pipeline_config.yaml
"""

import cv2
import sys
import yaml
import numpy as np
from pathlib import Path
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.detection.vehicle_detector import VehicleDetector


def main():
    with open("configs/pipeline_config.yaml") as f:
        config = yaml.safe_load(f)

    detector = VehicleDetector(
        model_path=config["models"]["vehicle_detector"]["path"],
    )

    source = sys.argv[1] if len(sys.argv) > 1 else 0
    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        logger.error(f"Cannot open: {source}")
        return

    # Data collection per kelas
    measurements = {
        "motorcycle": [],   # list of (relative_width, aspect_ratio)
        "car": [],
        "truck": [],
    }

    logger.info("=" * 50)
    logger.info("KALIBRASI MODE")
    logger.info("  m = label as MOTOR")
    logger.info("  c = label as MOBIL")
    logger.info("  t = label as TRUK")
    logger.info("  r = hitung RESULT")
    logger.info("  q = quit")
    logger.info("=" * 50)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame_h, frame_w = frame.shape[:2]
        vehicles = detector.detect(frame)

        for v in vehicles:
            x1, y1, x2, y2 = v.bbox
            bw = x2 - x1
            bh = y2 - y1
            rw = bw / frame_w
            aspect = bh / max(bw, 1)

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            info = f"rw={rw:.3f} ar={aspect:.2f} ({v.class_name})"
            cv2.putText(frame, info, (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        cv2.imshow("Calibration", frame)
        key = cv2.waitKey(1) & 0xFF

        if key == ord('q'):
            break
        elif key in (ord('m'), ord('c'), ord('t')):
            label = {'m': 'motorcycle', 'c': 'car', 't': 'truck'}[chr(key)]
            if vehicles:
                v = vehicles[0]  # Ambil kendaraan pertama
                bw = v.bbox[2] - v.bbox[0]
                bh = v.bbox[3] - v.bbox[1]
                rw = bw / frame_w
                aspect = bh / max(bw, 1)
                measurements[label].append((rw, aspect))
                logger.info(f"Recorded {label}: rw={rw:.3f}, aspect={aspect:.2f} "
                            f"(total: {len(measurements[label])})")
        elif key == ord('r'):
            _print_results(measurements)

    cap.release()
    cv2.destroyAllWindows()
    _print_results(measurements)


def _print_results(measurements: dict):
    """Hitung dan tampilkan threshold dari data kalibrasi."""
    print("\n" + "=" * 60)
    print("  CALIBRATION RESULTS")
    print("=" * 60)

    for label, data in measurements.items():
        if not data:
            print(f"\n  {label}: NO DATA")
            continue

        rws = [d[0] for d in data]
        ars = [d[1] for d in data]

        print(f"\n  {label} (n={len(data)}):")
        print(f"    Relative Width : min={min(rws):.3f}, "
              f"max={max(rws):.3f}, mean={np.mean(rws):.3f}")
        print(f"    Aspect Ratio   : min={min(ars):.3f}, "
              f"max={max(ars):.3f}, mean={np.mean(ars):.3f}")

    # Suggest thresholds
    if all(measurements.values()):
        moto_rw = [d[0] for d in measurements["motorcycle"]]
        car_rw = [d[0] for d in measurements["car"]]
        truck_rw = [d[0] for d in measurements["truck"]]
        moto_ar = [d[1] for d in measurements["motorcycle"]]

        print("\n" + "-" * 60)
        print("  SUGGESTED THRESHOLDS (copy to pipeline_config.yaml):")
        print("-" * 60)
        print(f"""
  classification:
    thresholds:
      motorcycle_max_rw: {max(moto_rw) + 0.02:.2f}
      car_min_rw: {min(car_rw) - 0.02:.2f}
      car_max_rw: {max(car_rw) + 0.02:.2f}
      large_vehicle_min_rw: {min(truck_rw) - 0.02:.2f}
      motorcycle_min_aspect: {min(moto_ar) - 0.1:.1f}
      car_max_aspect: 1.3
        """)


if __name__ == "__main__":
    main()
```

---

## 8. Phase 4: Testing & Evaluation

### 8.1 Unit Tests

```python
# tests/test_pipeline.py

import pytest
import cv2
import numpy as np
from unittest.mock import MagicMock, patch


class TestWheelClassifier:
    """Test klasifikasi roda berdasarkan size heuristic."""

    def setup_method(self):
        from src.classification.wheel_classifier import WheelClassifier
        self.classifier = WheelClassifier()

    def test_motorcycle_narrow_tall(self):
        """Motor: bounding box sempit dan tinggi."""
        result = self.classifier.classify(
            yolo_class="motorcycle",
            bbox=(400, 100, 480, 400),    # width=80, height=300
            frame_width=1920,
            frame_height=1080,
            yolo_confidence=0.85,
        )
        assert result.category == "roda_2"
        assert result.wheel_count == 2

    def test_car_medium_width(self):
        """Mobil: bounding box lebar sedang."""
        result = self.classifier.classify(
            yolo_class="car",
            bbox=(300, 200, 700, 600),    # width=400, height=400
            frame_width=1920,
            frame_height=1080,
            yolo_confidence=0.90,
        )
        assert result.category == "roda_4"
        assert result.wheel_count == 4

    def test_truck_very_wide(self):
        """Truk: bounding box sangat lebar."""
        result = self.classifier.classify(
            yolo_class="truck",
            bbox=(100, 100, 1100, 700),   # width=1000, height=600
            frame_width=1920,
            frame_height=1080,
            yolo_confidence=0.80,
        )
        assert result.category == "roda_6+"
        assert result.wheel_count == 6


class TestPlatePostProcessor:
    """Test post-processing OCR plat nomor."""

    def setup_method(self):
        from src.ocr.plate_postprocessor import PlatePostProcessor
        self.processor = PlatePostProcessor()

    def test_valid_plate(self):
        result = self.processor.process("B 1234 ABC", 0.9)
        assert result.cleaned_text == "B 1234 ABC"
        assert result.is_valid_format is True

    def test_ocr_confusion_zero_to_O(self):
        """0 di posisi huruf → harus jadi O."""
        result = self.processor.process("B0 1234 ABC", 0.8)
        # "B0" → prefix → digit 0 dikoreksi ke O → "BO"
        assert "BO" in result.cleaned_text

    def test_ocr_confusion_O_to_zero(self):
        """O di posisi angka → harus jadi 0."""
        result = self.processor.process("B 1O34 ABC", 0.8)
        assert "1034" in result.cleaned_text

    def test_invalid_format(self):
        result = self.processor.process("INVALID", 0.5)
        assert result.is_valid_format is False

    def test_special_chars_removed(self):
        result = self.processor.process("B-1234/ABC!", 0.7)
        assert "-" not in result.cleaned_text
        assert "/" not in result.cleaned_text
        assert "!" not in result.cleaned_text
```

### 8.2 Evaluation Script

```python
# scripts/benchmark.py
"""
Benchmark akurasi dan kecepatan pipeline.

Siapkan folder data/benchmark/ dengan struktur:
  data/benchmark/
    ├── images/
    │   ├── 001.jpg
    │   ├── 002.jpg
    │   └── ...
    └── labels.csv     ← ground truth

labels.csv format:
  filename,vehicle_type,wheel_category,plate_number
  001.jpg,car,roda_4,B 1234 ABC
  002.jpg,motorcycle,roda_2,D 5678 EF
"""

import csv
import cv2
import sys
import yaml
import time
from pathlib import Path
from loguru import logger

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.lpr_pipeline import LPRPipeline


def main():
    with open("configs/pipeline_config.yaml") as f:
        config = yaml.safe_load(f)

    pipeline = LPRPipeline(config)

    # Load ground truth
    benchmark_dir = Path("data/benchmark")
    labels = {}
    with open(benchmark_dir / "labels.csv") as f:
        reader = csv.DictReader(f)
        for row in reader:
            labels[row["filename"]] = row

    # Metrics
    total = 0
    vehicle_correct = 0
    wheel_correct = 0
    plate_detected = 0
    plate_correct = 0
    total_time = 0.0

    for filename, gt in labels.items():
        image_path = benchmark_dir / "images" / filename
        frame = cv2.imread(str(image_path))

        if frame is None:
            logger.warning(f"Cannot read: {image_path}")
            continue

        total += 1
        start = time.time()
        results = pipeline.process_frame(frame)
        elapsed = time.time() - start
        total_time += elapsed

        if not results:
            logger.warning(f"No detection: {filename}")
            continue

        r = results[0]  # Ambil deteksi pertama

        # Vehicle type accuracy
        if r.vehicle_type == gt["vehicle_type"]:
            vehicle_correct += 1

        # Wheel category accuracy
        if r.wheel_category == gt["wheel_category"]:
            wheel_correct += 1

        # Plate detection & accuracy
        if r.plate_number:
            plate_detected += 1
            gt_plate = gt["plate_number"].replace(" ", "").upper()
            det_plate = r.plate_number.replace(" ", "").upper()
            if det_plate == gt_plate:
                plate_correct += 1

    # Print results
    print("\n" + "=" * 60)
    print("  BENCHMARK RESULTS")
    print("=" * 60)
    print(f"  Total images       : {total}")
    print(f"  Vehicle type acc.  : {vehicle_correct}/{total} "
          f"({vehicle_correct/max(total,1):.1%})")
    print(f"  Wheel category acc.: {wheel_correct}/{total} "
          f"({wheel_correct/max(total,1):.1%})")
    print(f"  Plate detection    : {plate_detected}/{total} "
          f"({plate_detected/max(total,1):.1%})")
    print(f"  Plate OCR accuracy : {plate_correct}/{plate_detected or 1} "
          f"({plate_correct/max(plate_detected,1):.1%})")
    print(f"  Avg. time/frame    : {total_time/max(total,1)*1000:.1f}ms")
    print(f"  Avg. FPS           : {max(total,1)/max(total_time,0.001):.1f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
```

---

## 9. Referensi Dataset & Model

### 9.1 Pretrained Models

| Model | Download | Kegunaan |
|---|---|---|
| YOLOv8n (COCO) | `yolov8n.pt` — auto-download by ultralytics | Vehicle detection |
| YOLOv8s (COCO) | `yolov8s.pt` — auto-download by ultralytics | Vehicle detection (lebih akurat) |
| Plate Detector | Cari di [Roboflow Universe](https://universe.roboflow.com) "license plate" | Plate detection |
| PaddleOCR PP-OCRv4 | Auto-download by paddleocr | Plate OCR |

### 9.2 Dataset untuk Training Custom

| Dataset | Link | Keterangan |
|---|---|---|
| Roboflow License Plate | roboflow.com/universe → search "license plate" | Banyak dataset gratis, format YOLO ready |
| OpenALPR Benchmarks | github.com/openalpr/benchmarks | Benchmark dataset |
| CCPD (Chinese City Parking) | github.com/detectRecog/CCPD | 200K+ plat — bisa dipakai untuk plate detection training |
| Custom (WAJIB untuk production) | Kumpulkan sendiri dari CCTV Anda | Paling relevan & akurat untuk kondisi spesifik Anda |

### 9.3 Cara Quick-Start Tanpa Training

```bash
# 1. Vehicle detection → pakai COCO pretrained (sudah support car, motorcycle, truck, bus)
#    TIDAK perlu training, langsung pakai!

# 2. Plate detection → download dari Roboflow
#    Buka: https://universe.roboflow.com
#    Search: "license plate detection"
#    Download format: YOLOv8
#    Letakkan weight di: models/plate_detector.pt

# 3. OCR → pakai EasyOCR/PaddleOCR pretrained
#    TIDAK perlu training untuk prototype
```

---

## 10. Troubleshooting & Edge Cases

### 10.1 Known Issues & Solutions

| Problem | Penyebab | Solusi |
|---|---|---|
| Motor terdeteksi sebagai mobil | Confidence rendah, ukuran mirip | Turunkan `motorcycle_max_rw`, kalibrasi ulang |
| Plat tidak terdeteksi | Plat terlalu kecil / kamera terlalu jauh | Perbesar ROI, gunakan zoom camera |
| OCR salah baca karakter | Low contrast, blur, kotor | Tingkatkan preprocessing (CLAHE, sharpen) |
| FPS terlalu rendah | Model terlalu besar untuk CPU | Gunakan YOLOv8n, atau aktifkan GPU |
| "B 1234 A8C" → seharusnya "B 1234 ABC" | OCR confusion: B↔8 | Post-processor sudah handle ini |
| Kendaraan roda 3 (bajaj) | Tidak ada di COCO classes | Tambahkan custom class + training |
| Malam hari / gelap | Kurang cahaya | Tambah IR illuminator di gate |
| Plat kotor / buram | Debu, hujan | Super-resolution preprocessing (Phase Production) |

### 10.2 Checklist Sebelum Deploy

- [ ] Kalibrasi size heuristic per kamera (`scripts/calibrate_camera.py`)
- [ ] Test minimal 50 gambar per jenis kendaraan
- [ ] Benchmark FPS sesuai target (< 2 detik/frame)
- [ ] Test kondisi siang DAN malam
- [ ] Test plat bersih DAN kotor
- [ ] Pastikan post-processor menangani format plat wilayah Anda
- [ ] Siapkan fallback manual jika deteksi gagal

---

## 🚀 Quick Start (5 Menit Pertama)

```bash
# 1. Setup
git clone <your-repo>
cd lpr-mvp
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 2. Test dengan gambar
python scripts/run_image.py data/sample_images/test_01.jpg

# 3. Test dengan webcam
python scripts/run_video.py 0

# 4. Test dengan video file
python scripts/run_video.py data/sample_videos/parking_gate.mp4
```

---

> **Note**: Dokumen ini adalah living document. Update seiring perkembangan MVP.
> Prioritas: **Buat pipeline jalan dulu** (even if accuracy rendah) → lalu **iterasi improve** per komponen.

```
Dibuat: 2026-04-04
Author: LPR Development Team
Version: 1.0.0 (MVP)
```