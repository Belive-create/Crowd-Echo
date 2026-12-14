"""Unit tests for Computer Vision Pipeline & Polygon Zone Assignment
"""
import pytest
import os
from cv_pipeline import CVPipeline

def test_cv_pipeline_init():
    pipeline = CVPipeline()
    assert len(pipeline.zones) == 5
    assert "zone_a" in pipeline.zone_polygons
    assert pipeline.model is not None


def test_cv_pipeline_process_frame():
    pipeline = CVPipeline()
    result = pipeline.process_next_frame()
    
    assert "fps" in result
    assert "counts" in result
    assert "detections" in result
    assert isinstance(result["counts"], dict)
    assert len(result["counts"]) == 5
    assert pipeline.latest_frame is not None


def test_cv_pipeline_jpeg_encoding():
    pipeline = CVPipeline()
    jpeg_bytes = pipeline.get_jpeg_frame()
    assert len(jpeg_bytes) > 1000
    # JPEG magic bytes: FF D8
    assert jpeg_bytes[:2] == b'\xff\xd8'
