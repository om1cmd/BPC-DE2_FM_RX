"""Sphinx configuration for the BPC-DE2 FM receiver documentation."""

import builtins
import os
import sys

# -- Make the project modules importable ------------------------------------
# The project uses flat imports (``from radio_module import Radio``), because
# on the Raspberry Pi Pico all modules are copied next to each other. The same
# layout is reproduced here for autodoc.
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
for sub in ('',
            'libraries',
            'libraries/radio_module',
            'libraries/rotary_encoder',
            'component-verification/oled-display',
            'component-verification/radio_Si4703',
            'component-verification/rotary-encoder'):
    sys.path.insert(0, os.path.join(ROOT, sub))

# ``const()`` is a MicroPython built-in used by rotary.py; CPython has no such
# function, so provide a pass-through for the documentation build.
builtins.const = lambda value: value

# MicroPython-only modules that do not exist on a desktop Python. They are
# replaced by mocks so that the project modules can be imported by autodoc.
autodoc_mock_imports = ['framebuf', 'utime', 'micropython']


# The ``machine`` module cannot be a plain mock: rotary_irq_rp2.py combines
# the pin interrupt constants with ``|`` when it is imported. A minimal stub
# with real integer constants is used instead.
class _Pin:
    """Stub of ``machine.Pin`` used only to import the project modules."""

    IN = 0
    OUT = 1
    PULL_UP = 2
    IRQ_RISING = 8
    IRQ_FALLING = 4

    def __init__(self, *args, **kwargs):
        pass


class _Stub:
    """Stub of the other ``machine`` classes (I2C, Timer, PWM)."""

    PERIODIC = 1

    def __init__(self, *args, **kwargs):
        pass


_machine = type(sys)('machine')
_machine.Pin = _Pin
_machine.I2C = _machine.Timer = _machine.PWM = _Stub
sys.modules['machine'] = _machine

# -- Project information -----------------------------------------------------
project = 'BPC-DE2 FM Receiver'
author = 'Marek Mička, Šimon Tokarčík, Pavel Trojan, Alexandr Stoljar'
copyright = '2026, ' + author
release = ''

# -- General configuration ---------------------------------------------------
extensions = [
    'sphinx.ext.autodoc',
    'sphinx_rtd_theme',
    'sphinx.ext.viewcode',
]

html_theme = "sphinx_rtd_theme"

exclude_patterns = ['build', 'Thumbs.db', '.DS_Store']

# Show both the class docstring and the ``__init__`` docstring
autoclass_content = 'both'
autodoc_member_order = 'bysource'
autodoc_default_options = {
    'members': True,
    'show-inheritance': True,
}

# -- HTML output -------------------------------------------------------------
html_theme = 'sphinx_rtd_theme'
html_title = project
html_static_path = ['_static']
html_css_files = ['custom.css']
html_theme_options = {
    'collapse_navigation': False,
    'navigation_depth': 3,
}
