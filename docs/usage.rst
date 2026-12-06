Usage
=====

Installation on the Pico
------------------------

1. Flash MicroPython to the Raspberry Pi Pico W.
2. Copy these files to the board (the project uses flat imports, so they all
   have to be on the MicroPython path, i.e. in the root directory or in
   ``/lib``):

   * ``main.py``
   * ``libraries/radio_module/radio_module.py``
   * ``libraries/rotary_encoder/rotary.py``
   * ``libraries/rotary_encoder/rotary_irq_rp2.py``
   * ``libraries/sh1106.py``
   * ``libraries/gpio_devices.py``

3. Reset the board. ``main.py`` starts automatically.

No modules other than the ones above and the standard MicroPython firmware
(``machine``, ``framebuf``, ``utime``) are needed.

Controls
--------

.. list-table::
   :header-rows: 1
   :widths: 22 20 58

   * - Control
     - Action
     - Result
   * - Rotary encoder
     - Turn clockwise / counter-clockwise
     - Tunes the radio up / down in 0.1 MHz steps within 87.5-108.0 MHz.
   * - Seek button (push the encoder knob)
     - Press and release
     - Seeks the next station towards higher frequencies and stops at the first
       station with a sufficient signal. The seek stops at the upper band limit.
       When pressed again at upper band limit, seek starts at lowest frequency.
       Tuning continues from found frequency. The pin uses an internal pull-up
       and a rising-edge interrupt, so the seek starts when the knob is
       released.
   * - ``Ctrl+C`` in the MicroPython console
     - Press
     - Stops the program: the display is cleared and switched off and the tuner
       is powered down.

The tuning range can be changed in ``main.py`` (``minimum_frequency``,
``maximum_frequency``) according to the local bandplan. The direction of rotation
and the encoder step mode can be adjusted with the ``reverse`` and ``half_step``
parameters of :class:`rotary_irq_rp2.RotaryIRQ`. Some encoders count every
detent, others every second one; set ``half_step`` to ``True`` or ``False``
according to the encoder used.

Inputs and outputs
------------------

.. list-table::
   :header-rows: 1
   :widths: 22 22 56

   * - Input
     - Connected to
     - Description
   * - FM broadcast signal
     - Si4703
     - Received by the Si4703 module (the headphones serve as an antenna),
       which also decodes the RDS data.
   * - Rotary encoder (CLK, DT)
     - GP12, GP3
     - Manual tuning.
   * - Seek button (encoder push switch, SW)
     - GP2
     - Starts the automatic station seek.

.. list-table::
   :header-rows: 1
   :widths: 22 22 56

   * - Output
     - Connected to
     - Description
   * - Audio
     - Si4703 headphone output
     - Audio of the tuned station. The volume is currently fixed at the lowest
       setting configured by :meth:`radio_module.Radio.Init`.
   * - OLED display
     - I2C, SDA GP4, SCL GP5
     - Frequency, signal strength and RDS data.
   * - Serial console
     - USB
     - Prints a message when the program is stopped.

Display
-------

The OLED display (128x64 pixels, 8x8 font, 16 characters per line) shows::

    FREQ: 97.4 MHz        tuned frequency
    RSSI: 32 dBuV         received signal strength

    PS: RADIO 1           RDS Program Service name (station name)
    RadioText line 1      RDS RadioText, e.g. the current song,
    RadioText line 2      wrapped to 4 lines of 16 characters
    RadioText line 3
    RadioText line 4

RDS data appear a short time after tuning, once the station has transmitted
them. The station name usually arrives within a second or two, the RadioText can
take longer and not every station transmits it. Until the first RDS group is
received, and for stations without RDS, the display shows ``RDS: no data``. With
a weak signal (low RSSI) the RDS data are often incomplete or missing.

Using the driver on its own
---------------------------

The Si4703 driver can be used without the rest of the project:

.. code-block:: python

    from machine import I2C, Pin
    from radio_module import Radio

    i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)
    radio = Radio(i2c, Pin(22, Pin.OUT))
    radio.Init()

    radio.SetChannel(974)           # 97.4 MHz
    print(radio.GetRSSI())          # e.g. 32
    info = radio.ReadRDS(8000)      # wait up to 8 s for RDS data
    print(info['ps'], info['rt'])

See :class:`radio_module.Radio` for the complete list of methods.
