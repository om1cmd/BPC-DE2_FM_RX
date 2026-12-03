Architecture
============

Modules
-------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Module
     - Description
   * - :mod:`main`
     - Main program: tunes the radio with the rotary encoder and the seek
       button and displays the data on the OLED display.
   * - :mod:`radio_module`
     - Driver for the Silicon Labs Si4703 FM tuner with RDS support.
   * - :mod:`sh1106`
     - Driver for the SH1106 OLED display over I2C.
   * - :mod:`rotary`
     - Platform-independent rotary encoder logic.
   * - :mod:`rotary_irq_rp2`
     - Rotary encoder driver for the Raspberry Pi Pico (interrupts).
   * - :mod:`gpio_devices`
     - Classes for common input/output components (button, LEDs).
   * - :mod:`oled`, :mod:`radio_verification`, :mod:`encoder_test`
     - Verification scripts of the individual components.

The dependencies between the modules are::

    main ──┬── radio_module
           ├── sh1106
           ├── gpio_devices
           └── rotary_irq_rp2 ── rotary

Program flow
------------

The program follows one rule: **interrupt handlers only set flags, all I2C
communication happens in the main loop.** The Si4703 and the OLED display share
one I2C bus, so this guarantees that the bus is never accessed from two places
at the same time and that the handlers stay short.

.. list-table::
   :header-rows: 1
   :widths: 30 25 45

   * - Event
     - Source
     - Handling
   * - Encoder turned
     - Interrupt on CLK and DT edges
     - The encoder listener sets ``encoder_changed_value``; the main loop then
       calls :meth:`radio_module.Radio.SetChannel`.
   * - Seek button (encoder push switch) released
     - Rising-edge interrupt on GP2
     - The handler sets ``seek_button_pressed``; the main loop then calls
       :meth:`radio_module.Radio.SeekUp` and moves the encoder to the frequency
       that was found.
   * - Screen refresh
     - Timer, every 250 ms
     - The timer handler sets ``screen_refresh_due``; the main loop reads the
       frequency, RSSI, station name and RadioText and redraws the display
       only if something has changed.
   * - RDS polling
     - Main loop, every 40 ms
     - :meth:`radio_module.Radio.RdsUpdate` checks for a new RDS group and
       decodes it.

The main loop itself runs every 10 ms. :meth:`~radio_module.Radio.SetChannel`
and :meth:`~radio_module.Radio.Seek` block until the tuner reports that the
operation is complete (the STC flag); both also clear the stored RDS data of the
previous station.

Redrawing the display transfers the whole frame buffer (1 kB) over a 100 kHz I2C
bus, which takes a noticeable time. The display is therefore redrawn only when
its contents change, to leave enough time for RDS polling.

Constants at the top of :mod:`main` can be used to tune the timing and the layout:
``RDS_POLL_MS``, ``SCREEN_REFRESH_MS``, ``CHARS_PER_LINE`` and ``RT_MAX_LINES``.

RDS decoding
------------

The Si4703 delivers every RDS group in four 16-bit registers (blocks A to D).
:meth:`radio_module.Radio.RdsUpdate` reads them when the RDSR flag is set:

1. The block error rate of each block is checked. Groups with more errors than
   ``max_err`` (by default 1, i.e. at most 1-2 corrected errors per block) are
   discarded.
2. Block A holds the *Program Identification* (PI) code and bits 5 to 9 of
   block B hold the *Program Type* (PTY).
3. The group type is read from block B:

   * **Groups 0A/0B** carry the *Program Service* (PS) name, the 8-character
     station name, two characters per group.
   * **Groups 2A/2B** carry the *RadioText* (RT), up to 64 characters; 4
     characters per 2A group (blocks C and D) and 2 characters per 2B group
     (block D). When the text A/B flag changes, a new text has started and the
     stored text is cleared.

The decoded values are stored in the ``rds_ps``, ``rds_rt``, ``rds_pi`` and
``rds_pty`` attributes and are available as text through
:meth:`~radio_module.Radio.GetPS` and :meth:`~radio_module.Radio.GetRT`.
:meth:`~radio_module.Radio.ReadRDS` wraps the whole process for simple use: it
collects groups for a limited time and returns a dictionary.

Third-party code
----------------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Module
     - Origin
   * - :mod:`radio_module`
     - Based on the MicroPython Si4703 library by Chi Zhang
       (https://github.com/bh1rio/micropython-si4703), extended with RSSI and
       RDS support.
   * - :mod:`rotary`, :mod:`rotary_irq_rp2`
     - MicroPython rotary encoder library by Mike Teachman
       (https://github.com/miketeachman/micropython-rotary), MIT license.
   * - :mod:`gpio_devices`, :mod:`sh1106`
     - From the BPC-DE2 course by Tomáš Frýza
       (https://gitlab.fekt.vut.cz/fryza/micropython-course-labs).
