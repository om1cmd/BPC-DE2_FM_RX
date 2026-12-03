BPC-DE2 FM Receiver
===================

This is the documentation of an FM radio receiver with digital tuning, created
as a project for the digital electronics course BPC-DE2 at BUT FEEC. The
receiver is tuned with a rotary encoder, the audio is routed to headphones and
information such as the frequency, the signal strength and the RDS text is shown
on an OLED display.

FM broadcasts can carry Radio Data System (RDS) data alongside the audio signal.
This inaudible digital data can include the station name and *RadioText*, such
as the currently playing song or other short messages, which a compatible
receiver can decode. The receiver decodes both and displays them.

The firmware is written in MicroPython for the Raspberry Pi Pico W.

.. toctree::
   :maxdepth: 2
   :caption: User guide

   hardware
   usage

.. toctree::
   :maxdepth: 2
   :caption: Developer guide

   architecture
   api/index

Indices
-------

* :ref:`genindex`
* :ref:`modindex`
