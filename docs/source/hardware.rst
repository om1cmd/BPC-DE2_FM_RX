Hardware
========

Components
----------

.. list-table::
   :header-rows: 1
   :widths: 20 25 55

   * - Component
     - Model
     - Purpose
   * - Microcontroller
     - Raspberry Pi Pico W
     - Controls the receiver and coordinates its components.
   * - I2C FM radio tuner
     - Si4703
     - Receives FM stations and provides audio and RDS data.
   * - I2C OLED display
     - SH1106 (128x64 pixels)
     - Displays station and other receiver information.
   * - Rotary encoder
     - KY-040
     - Lets the user tune the radio. Its push switch (SW) starts the automatic
       station seek.

Pin assignment
--------------

The pins below are the ones configured in :mod:`main`. If the wiring is
changed, change the pin numbers in :func:`main.main` accordingly.

.. list-table::
   :header-rows: 1
   :widths: 30 20 50

   * - Signal
     - Pico GPIO
     - Note
   * - I2C0 SDA (Si4703 and OLED)
     - GP4
     - Both devices share one I2C bus.
   * - I2C0 SCL (Si4703 and OLED)
     - GP5
     - Bus clock is 100 kHz; the Si4703 does not support more than 400 kHz.
   * - Si4703 reset
     - GP22
     - Used during start-up to select the 2-wire (I2C) mode.
   * - Rotary encoder CLK
     - GP12
     - Interrupt on both edges.
   * - Rotary encoder DT
     - GP3
     - Interrupt on both edges.
   * - Seek button (encoder push switch, SW)
     - GP2
     - Internal pull-up; pushing the encoder knob connects the pin to ground.

.. figure:: ../visualization-graphics/pinout_schematic.png
   :alt: Pinout schematic
   :width: 100%

   Pinout schematic. Parts of the schematic, such as the GPIO connections, may
   be subject to change.

Block diagram
-------------

.. figure:: ../visualization-graphics/block_diagram.png
   :alt: Block diagram
   :width: 100%

   Block diagram of the receiver.

Si4703 start-up
---------------

The Si4703 must be put into the 2-wire (I2C) mode when it is powered up: the
SEN pin must be high and the SDA line low while the chip is reset. Common
Si4703 modules already pull SEN high and SDA is low before a transfer starts, so
:meth:`radio_module.Radio.Init` only has to reset the chip (RST low for 100 ms,
then high). Without this reset the chip does not appear on the I2C bus.
