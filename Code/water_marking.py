import sys
import numpy as np
from PIL import Image
from osgeo import gdal
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QVBoxLayout, QPushButton, QFileDialog, QMessageBox, QLineEdit
from PyQt5.QtGui import QImage
import os

class CombinedWatermarkApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Embed Text + Image Watermark")
        self.image_path = ""
        self.wm_img_path = ""
        self.output_path = ""

        layout = QVBoxLayout()

        self.label = QLabel("Select source image:")
        layout.addWidget(self.label)

        btn1 = QPushButton("1. Upload Source Image")
        btn1.clicked.connect(self.select_image)
        layout.addWidget(btn1)

        btn2 = QPushButton("2. Upload Watermark Image")
        btn2.clicked.connect(self.select_watermark_image)
        layout.addWidget(btn2)

        self.text_input = QLineEdit()
        self.text_input.setPlaceholderText("Enter text to embed as watermark")
        layout.addWidget(self.text_input)

        btn3 = QPushButton("3. Save Output Image")
        btn3.clicked.connect(self.save_output)
        layout.addWidget(btn3)

        self.setLayout(layout)

    def select_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.bmp *.tif *.tiff)")
        if path:
            self.image_path = path
            self.label.setText(f"Source image: {os.path.basename(path)}")

    def select_watermark_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Watermark Image", "", "PNG Images (*.png)")
        if path:
            self.wm_img_path = path

    def save_output(self):
        if not self.image_path:
            QMessageBox.warning(self, "Error", "No image selected.")
            return

        text = self.text_input.text()
        if not text:
            QMessageBox.warning(self, "Error", "Please enter text to embed.")
            return

        output_path, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "PNG Image (*.png);;TIFF Image (*.tif)")
        if not output_path:
            return

        # ----- Embed text using LSB -----
        img = Image.open(self.image_path).convert("RGB")
        pixels = np.array(img)

        # Add "WMK::" prefix to the message
        text_with_prefix = "WMK::" + text
        message_bin = ''.join(f"{ord(c):08b}" for c in text_with_prefix) + '00000000'

        if len(message_bin) > pixels.size:
            QMessageBox.critical(self, "Error", "Message too long for the image.")
            return

        msg_index = 0
        for row in pixels:
            for pixel in row:
                for channel in range(3):
                    if msg_index < len(message_bin):
                        pixel[channel] = (pixel[channel] & 0xFE) | int(message_bin[msg_index])
                        msg_index += 1

        # ----- Optional image watermark blend -----
        if self.wm_img_path:
            wm_img = QImage(self.wm_img_path)
            wm_img = wm_img.scaled(int(pixels.shape[1] * 0.3), int(pixels.shape[0] * 0.3))
            wm_width, wm_height = wm_img.width(), wm_img.height()

            wm_rgb = np.zeros((wm_height, wm_width, 3), dtype=np.float32)
            wm_alpha = np.zeros((wm_height, wm_width), dtype=np.float32)

            for y in range(wm_height):
                for x in range(wm_width):
                    color = wm_img.pixelColor(x, y)
                    wm_alpha[y, x] = color.alpha() / 255.0 * 0.3
                    wm_rgb[y, x, 0] = color.red()
                    wm_rgb[y, x, 1] = color.green()
                    wm_rgb[y, x, 2] = color.blue()

            y_start = pixels.shape[0] - wm_height - 10
            x_start = pixels.shape[1] - wm_width - 10

            roi = pixels[y_start:y_start+wm_height, x_start:x_start+wm_width, :].astype(np.float32)
            blended = (1 - wm_alpha[..., None]) * roi + wm_alpha[..., None] * wm_rgb
            pixels[y_start:y_start+wm_height, x_start:x_start+wm_width, :] = blended.clip(0, 255).astype(np.uint8)

        Image.fromarray(pixels.astype(np.uint8)).save(output_path)
        QMessageBox.information(self, "Success", f"Watermarked image saved:\n{output_path}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    win = CombinedWatermarkApp()
    win.show()
    sys.exit(app.exec_())
