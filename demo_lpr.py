"""
Demo LPR — Tes pipeline deteksi plat nomor secara visual.

Script ini untuk memverifikasi hasil training model YOLO tanpa memerlukan
Arduino atau database. Membuka webcam dan menampilkan deteksi + OCR real-time.

Penggunaan:
    python demo_lpr.py              # Webcam real-time (kamera 0)
    python demo_lpr.py --kamera 1   # Kamera indeks 1
    python demo_lpr.py --gambar path/ke/foto.jpg  # Tes dari file gambar
    python demo_lpr.py --folder path/ke/folder    # Tes semua gambar di folder
"""

import argparse
import os
import sys
import time
import glob

import cv2
from cv.detector import DetektorPlat
from cv.ocr import baca_plat
import torch


print(torch.cuda.is_available())
print(torch.cuda.get_device_name(0))


def demo_webcam(sumber_kamera=0):
    """Menjalankan demo deteksi plat real-time dari webcam.

    Tekan 'q' untuk keluar, 's' untuk menyimpan screenshot.
    """
    detektor = DetektorPlat()
    cap = cv2.VideoCapture(sumber_kamera)

    if not cap.isOpened():
        print(f"[ERROR] Kamera {sumber_kamera} tidak bisa dibuka!")
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    print("=" * 50)
    print("  DEMO LPR — Deteksi Plat Nomor Real-Time")
    print("  Tekan Q untuk keluar, S untuk screenshot")
    print("=" * 50)

    jumlah_deteksi = 0
    fps_waktu = time.time()
    fps_counter = 0
    fps_display = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[ERROR] Gagal membaca frame dari kamera")
            break

        # Hitung FPS
        fps_counter += 1
        if time.time() - fps_waktu >= 1.0:
            fps_display = fps_counter
            fps_counter = 0
            fps_waktu = time.time()

        # Deteksi plat
        potongan = detektor.deteksi(frame)
        tampilan = frame.copy()

        # Jalankan deteksi ulang untuk mendapatkan bounding box
        hasil = detektor.model(frame, conf=detektor.threshold, verbose=False)

        for r in hasil:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])

                # Crop plat untuk OCR
                pad = 5
                cx1 = max(0, x1 - pad)
                cy1 = max(0, y1 - pad)
                cx2 = min(frame.shape[1], x2 + pad)
                cy2 = min(frame.shape[0], y2 + pad)
                gambar_plat = frame[cy1:cy2, cx1:cx2]

                # OCR
                teks_plat = baca_plat(gambar_plat)

                # Gambar bounding box (hijau jika terbaca, kuning jika tidak)
                if teks_plat:
                    warna = (0, 255, 0)  # Hijau
                    label = f"{teks_plat} ({conf:.0%})"
                    jumlah_deteksi += 1
                else:
                    warna = (0, 255, 255)  # Kuning
                    label = f"??? ({conf:.0%})"

                cv2.rectangle(tampilan, (x1, y1), (x2, y2), warna, 2)

                # Background label
                (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
                cv2.rectangle(tampilan, (x1, y1 - th - 10), (x1 + tw, y1), warna, -1)
                cv2.putText(
                    tampilan,
                    label,
                    (x1, y1 - 5),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.7,
                    (0, 0, 0),
                    2,
                )

        # Info overlay
        cv2.putText(
            tampilan,
            f"FPS: {fps_display}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            tampilan,
            f"Deteksi total: {jumlah_deteksi}",
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        cv2.putText(
            tampilan,
            "Tekan Q=keluar, S=screenshot",
            (10, tampilan.shape[0] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
        )

        cv2.imshow("Demo LPR - DPKB", tampilan)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        elif key == ord("s"):
            os.makedirs("data/screenshot", exist_ok=True)
            nama = f"data/screenshot/demo_{int(time.time())}.jpg"
            cv2.imwrite(nama, frame)
            print(f"[SCREENSHOT] Disimpan: {nama}")

    cap.release()
    cv2.destroyAllWindows()
    print(f"\nTotal deteksi berhasil: {jumlah_deteksi}")


def demo_gambar(path_gambar):
    """Menjalankan deteksi + OCR pada satu file gambar."""
    detektor = DetektorPlat()

    frame = cv2.imread(path_gambar)
    if frame is None:
        print(f"[ERROR] Tidak bisa membaca gambar: {path_gambar}")
        return

    print(f"\nMemproses: {path_gambar}")
    print("-" * 50)

    hasil = detektor.model(frame, conf=detektor.threshold, verbose=False)
    tampilan = frame.copy()
    ada_deteksi = False

    for r in hasil:
        for box in r.boxes:
            ada_deteksi = True
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            conf = float(box.conf[0])

            pad = 5
            cx1 = max(0, x1 - pad)
            cy1 = max(0, y1 - pad)
            cx2 = min(frame.shape[1], x2 + pad)
            cy2 = min(frame.shape[0], y2 + pad)
            gambar_plat = frame[cy1:cy2, cx1:cx2]

            teks_plat = baca_plat(gambar_plat)

            if teks_plat:
                warna = (0, 255, 0)
                label = f"{teks_plat} ({conf:.0%})"
                print(f"  [OK] Plat: {teks_plat}  (confidence: {conf:.2%})")
            else:
                warna = (0, 255, 255)
                label = f"??? ({conf:.0%})"
                print(
                    f"  [--] Plat terdeteksi tapi OCR gagal  (confidence: {conf:.2%})"
                )

            cv2.rectangle(tampilan, (x1, y1), (x2, y2), warna, 2)
            (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
            cv2.rectangle(tampilan, (x1, y1 - th - 10), (x1 + tw, y1), warna, -1)
            cv2.putText(
                tampilan,
                label,
                (x1, y1 - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 0, 0),
                2,
            )

    if not ada_deteksi:
        print("  [--] Tidak ada plat terdeteksi")

    cv2.imshow(f"Demo LPR - {os.path.basename(path_gambar)}", tampilan)
    print("\nTekan sembarang tombol untuk lanjut...")
    cv2.waitKey(0)
    cv2.destroyAllWindows()


def demo_folder(path_folder):
    """Menjalankan deteksi + OCR pada semua gambar di folder."""
    ekstensi = ("*.jpg", "*.jpeg", "*.png", "*.bmp")
    daftar_gambar = []
    for ext in ekstensi:
        daftar_gambar.extend(glob.glob(os.path.join(path_folder, ext)))

    if not daftar_gambar:
        print(f"[ERROR] Tidak ada gambar ditemukan di: {path_folder}")
        return

    daftar_gambar.sort()
    print(f"\nDitemukan {len(daftar_gambar)} gambar di: {path_folder}")
    print("=" * 50)

    berhasil = 0
    gagal_ocr = 0
    tidak_ada = 0

    detektor = DetektorPlat()

    for path_gambar in daftar_gambar:
        frame = cv2.imread(path_gambar)
        if frame is None:
            print(f"  [SKIP] Tidak bisa baca: {path_gambar}")
            continue

        nama_file = os.path.basename(path_gambar)
        hasil = detektor.model(frame, conf=detektor.threshold, verbose=False)

        plat_list = []
        for r in hasil:
            for box in r.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                conf = float(box.conf[0])
                pad = 5
                cx1 = max(0, x1 - pad)
                cy1 = max(0, y1 - pad)
                cx2 = min(frame.shape[1], x2 + pad)
                cy2 = min(frame.shape[0], y2 + pad)
                gambar_plat = frame[cy1:cy2, cx1:cx2]
                teks = baca_plat(gambar_plat)
                plat_list.append((teks, conf))

        if not plat_list:
            print(f"  [--] {nama_file}: Tidak ada plat terdeteksi")
            tidak_ada += 1
        else:
            for teks, conf in plat_list:
                if teks:
                    print(f"  [OK] {nama_file}: {teks} ({conf:.0%})")
                    berhasil += 1
                else:
                    print(f"  [--] {nama_file}: Deteksi OK, OCR gagal ({conf:.0%})")
                    gagal_ocr += 1

    print("\n" + "=" * 50)
    print(f"  RINGKASAN:")
    print(f"    Berhasil (deteksi+OCR) : {berhasil}")
    print(f"    Deteksi OK, OCR gagal  : {gagal_ocr}")
    print(f"    Tidak ada deteksi      : {tidak_ada}")
    print(f"    Total gambar           : {len(daftar_gambar)}")
    print("=" * 50)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Demo LPR — Tes deteksi plat nomor")
    parser.add_argument(
        "--kamera", type=int, default=0, help="Indeks kamera (default: 0)"
    )
    parser.add_argument("--gambar", type=str, help="Path ke file gambar untuk tes")
    parser.add_argument(
        "--folder", type=str, help="Path ke folder gambar untuk batch tes"
    )
    args = parser.parse_args()

    if args.gambar:
        demo_gambar(args.gambar)
    elif args.folder:
        demo_folder(args.folder)
    else:
        demo_webcam(args.kamera)
