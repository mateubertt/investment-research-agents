"""Diapositivas para tesis de inversion en acciones listadas (comite de inversion).

Extiende MckEngine (skill mck-ppt-design) manteniendo su estilo McKinsey.
"""
import os
import sys

_MCK = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "mck-ppt-design")
if _MCK not in sys.path:
    sys.path.insert(0, _MCK)

from .engine import TesisEngine  # noqa: E402,F401
