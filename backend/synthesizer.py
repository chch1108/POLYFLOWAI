from PIL import Image, ImageFilter, ImageOps
import numpy as np
import cv2
from io import BytesIO

def flow_simulation_overlay_pil(pil_img, alpha=0.55):
    """
    produce pseudo-flow heatmap overlaid PIL image
    """
    arr = np.array(pil_img.convert("L"))
    _, mask = cv2.threshold(arr, 0, 255, cv2.THRESH_OTSU)
    obj = cv2.bitwise_not(mask) if mask.mean() > 127 else mask
    obj = cv2.medianBlur(obj, 5)
    dist = cv2.distanceTransform(obj, cv2.DIST_L2, 5)
    if dist.max() == 0:
        dist_norm = dist
    else:
        dist_norm = dist / dist.max()
    risk_map = 1.0 - dist_norm
    heat = np.uint8(risk_map * 255)
    heat_color = cv2.applyColorMap(heat, cv2.COLORMAP_JET)
    base = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    blended = cv2.addWeighted(base, 1.0-alpha, heat_color, alpha, 0)
    return Image.fromarray(cv2.cvtColor(blended, cv2.COLOR_BGR2RGB))

def heuristic_patch_modify(pil_img, mode="widen", factor=1.2):
    """
    Simple heuristic "synthesizer" that dilates/thickens narrow regions:
    mode: 'widen' -> morphological dilation; 'erode' -> shrink
    Returns PIL Image.
    """
    arr = np.array(pil_img.convert("L"))
    _, mask = cv2.threshold(arr, 0, 255, cv2.THRESH_OTSU)
    kernel_size = max(1, int(3 * factor))
    kernel = np.ones((kernel_size, kernel_size), np.uint8)
    if mode == "widen":
        mod = cv2.dilate(mask, kernel, iterations=1)
    else:
        mod = cv2.erode(mask, kernel, iterations=1)
    # combine mod with background (use original brightness)
    colored = cv2.cvtColor(arr, cv2.COLOR_GRAY2BGR)
    # use mod where object, else background
    blended = np.where(mod[...,None] > 0, colored, colored)
    return Image.fromarray(blended)
