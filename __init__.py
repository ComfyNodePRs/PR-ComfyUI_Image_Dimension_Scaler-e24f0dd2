"""
Image Dimension Scaler node for ComfyUI.

Takes an image input and outputs scaled width/height dimensions that preserve
the original aspect ratio, with pixel alignment and optional size constraints.
"""
from __future__ import annotations

import math
from typing import Tuple

from comfy_api.latest import ComfyExtension, io


class ImageDimensionScaler(io.ComfyNode):
    """
    Scale image dimensions while preserving aspect ratio.

    Outputs both raw (float) and step-aligned (int) width and height values.
    Optionally constrains the largest dimension and total pixel count.
    """

    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="ImageDimensionScaler",
            display_name="Image Dimension Scaler",
            category="image/util",
            inputs=[
                io.Image.Input(
                    "image",
                    tooltip="Input image to measure dimensions from.",
                ),
                io.Combo.Input(
                    "pixel_alignment",
                    options=[4, 8, 16, 32, 64],
                    default=8,
                    tooltip="Round output dimensions to this multiple.",
                ),
                io.Int.Input(
                    "max_pixels_side",
                    default=1024,
                    min=1,
                    max=8192,
                    step=1,
                    tooltip="Max total pixels = this value squared (e.g. 1024 means 1024x1024 max).",
                ),
                io.Boolean.Input(
                    "limit_largest_dim",
                    default=True,
                    tooltip="If enabled, cap the largest dimension at 1280.",
                ),
                io.Int.Input(
                    "largest_dim_cap",
                    default=1280,
                    min=64,
                    max=8192,
                    step=1,
                    tooltip="Maximum value for the largest dimension when limit_largest_dim is enabled.",
                ),
            ],
            outputs=[
                io.Int.Output("width"),
                io.Int.Output("height"),
                io.Float.Output("width_float"),
                io.Float.Output("height_float"),
            ],
        )

    @classmethod
    def execute(
        cls,
        image,
        pixel_alignment: int,
        max_pixels_side: int,
        limit_largest_dim: bool,
        largest_dim_cap: int,
    ) -> io.NodeOutput:
        # Get original dimensions from the image tensor.
        # Image shape: (batch, height, width, channels)
        orig_height = image.shape[1]
        orig_width = image.shape[2]

        aspect_ratio = orig_width / orig_height

        # Start with original dimensions as floats.
        w = float(orig_width)
        h = float(orig_height)

        # Constraint 1: limit largest dimension.
        if limit_largest_dim:
            current_max = max(w, h)
            if current_max > largest_dim_cap:
                scale = largest_dim_cap / current_max
                w *= scale
                h *= scale

        # Constraint 2: limit total pixels.
        max_allowed_pixels = max_pixels_side * max_pixels_side
        current_pixels = w * h
        if current_pixels > max_allowed_pixels:
            scale = math.sqrt(max_allowed_pixels / current_pixels)
            w *= scale
            h *= scale

        # Float outputs (exact scaled dimensions).
        width_float = w
        height_float = h

        # Align width to pixel_alignment, then derive height from aspect ratio.
        aligned_w = _align_to_step(w, pixel_alignment)
        aligned_h_raw = aligned_w / aspect_ratio
        aligned_h = _align_to_step(aligned_h_raw, pixel_alignment)

        # Ensure minimum dimensions.
        aligned_w = max(pixel_alignment, aligned_w)
        aligned_h = max(pixel_alignment, aligned_h)

        return io.NodeOutput(
            int(aligned_w),
            int(aligned_h),
            round(width_float, 4),
            round(height_float, 4),
        )


def _align_to_step(value: float, step: int) -> int:
    """Round a value to the nearest multiple of step."""
    return round(value / step) * step


class ImageDimensionScalerExtension(ComfyExtension):
    async def get_node_list(self) -> list[type[io.ComfyNode]]:
        return [ImageDimensionScaler]


async def comfy_entrypoint() -> ImageDimensionScalerExtension:
    return ImageDimensionScalerExtension()
