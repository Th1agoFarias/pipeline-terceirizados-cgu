import logging

from pipelines.engine import ELTEngine

logging.basicConfig(level=logging.INFO)

engine = ELTEngine()

engine.validate_bronze()