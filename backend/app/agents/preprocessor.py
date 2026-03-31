import cv2
import numpy as np
from PIL import Image
import os

def preprocess_image(image_path: str) -> str:
    img = cv2.imread(image_path)
    if img is None:
        raise ValueError(f"Could not read image at {image_path}")

    # Convert to grayscale
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Deskew
    coords = np.column_stack(np.where(gray < 200))
    if len(coords) > 0:
        angle = cv2.minAreaRect(coords)[-1]
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        if abs(angle) < 30:
            h, w = gray.shape
            center = (w // 2, h // 2)
            M = cv2.getRotationMatrix2D(center, angle, 1.0)
            gray = cv2.warpAffine(gray, M, (w, h),
                flags=cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_REPLICATE)

    # Denoise
    denoised = cv2.fastNlMeansDenoising(gray, h=10)

    # Binarize using Otsu
    _, binary = cv2.threshold(denoised, 0, 255,
        cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # Save preprocessed image
    base = os.path.splitext(image_path)[0]
    out_path = f"{base}_preprocessed.png"
    cv2.imwrite(out_path, binary)
    return out_path