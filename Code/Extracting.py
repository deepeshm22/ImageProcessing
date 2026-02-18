from tkinter import Tk, filedialog
from PIL import Image
import numpy as np

def extract_watermark():
    Tk().withdraw()
    image_path = filedialog.askopenfilename(title="Select watermarked image", filetypes=[("Image files", "*.png;*.jpg;*.bmp")])
    if not image_path:
        print("No image selected. Exiting.")
        return

    try:
        img = Image.open(image_path).convert("RGB")
        pixels = np.array(img)
        binary_data = []

        for row in pixels:
            for pixel in row:
                for channel in range(3):
                    binary_data.append(str(pixel[channel] & 1))

        message = []
        for i in range(0, len(binary_data), 8):
            byte = ''.join(binary_data[i:i+8])
            if byte == '00000000':
                break
            message.append(chr(int(byte, 2)))

        extracted_text = ''.join(message)

        if extracted_text.startswith("WMK::"):
            print("Extracted watermark text:", extracted_text[5:])  # strip off WMK::
        else:
            print("No watermark found.")

    except Exception as e:
        print(f"Error: {str(e)}")

if __name__ == "__main__":
    extract_watermark()
