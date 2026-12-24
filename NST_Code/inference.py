"""Run the trained AdaIN model without importing the training framework."""

from functools import lru_cache
from pathlib import Path

import numpy as np
import onnxruntime
from PIL import Image


MODEL_PATH = Path(__file__).resolve().parent / 'experiment' / 'final_exp' / 'adain.onnx'
MAX_IMAGE_SIDE = 512
# Three pooling layers must leave at least two pixels for reflection padding.
MIN_IMAGE_SIDE = 9


@lru_cache(maxsize=1)
def _inference_session():
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    return onnxruntime.InferenceSession(
        MODEL_PATH, sess_options=options, providers=['CPUExecutionProvider']
    )


def _prepare_image(image):
    width, height = image.size
    longest_side = max(width, height)
    if longest_side > MAX_IMAGE_SIDE:
        width = max(1, width * MAX_IMAGE_SIDE // longest_side)
        height = max(1, height * MAX_IMAGE_SIDE // longest_side)
        image = image.resize((width, height), Image.Resampling.BILINEAR)

    pixels = np.asarray(image, dtype=np.float32) / 255
    pad_width = max(0, MIN_IMAGE_SIDE - width)
    pad_height = max(0, MIN_IMAGE_SIDE - height)
    if pad_width or pad_height:
        pixels = np.pad(pixels, ((0, pad_height), (0, pad_width), (0, 0)), mode='edge')
    return np.ascontiguousarray(pixels.transpose(2, 0, 1)[None]), (width, height)


def style_transfer(content_image, style_image, alpha):
    content, (width, height) = _prepare_image(content_image)
    style, _ = _prepare_image(style_image)
    (stylized,) = _inference_session().run(
        ['stylized'], {'content': content, 'style': style, 'alpha': np.asarray(alpha, dtype=np.float32)}
    )

    # Crop decoder rounding and any edge padding to the resized content dimensions.
    output = stylized[0, :, :height, :width].transpose(1, 2, 0)
    return Image.fromarray((output.clip(0, 1) * 255).astype(np.uint8))
