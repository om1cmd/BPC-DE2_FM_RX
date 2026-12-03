# MIT License (MIT)
# Copyright (c) 2020 Mike Teachman
# Copyright (c) 2021 Eric Moyer
# https://opensource.org/licenses/MIT

# Platform-specific MicroPython code for the rotary encoder module
# Raspberry Pi Pico implementation

# Documentation:
#   https://github.com/MikeTeachman/micropython-rotary

"""
Rotary encoder driver for the Raspberry Pi Pico (RP2).

Implements the hardware access (pins and interrupts) for the platform
independent ``Rotary`` class. Both encoder signals generate interrupts on
rising and falling edges.

Example
-------
.. code-block:: python

    from rotary_irq_rp2 import RotaryIRQ

    encoder = RotaryIRQ(pin_num_clk=12, pin_num_dt=13, min_val=0, max_val=5,
                        range_mode=RotaryIRQ.RANGE_WRAP)
    print(encoder.value())

Authors:
---------
- Mike Teachman
- Eric Moyer

Docstrings made by Simon Tokarcik
"""

from machine import Pin
from rotary import Rotary

IRQ_RISING_FALLING = Pin.IRQ_RISING | Pin.IRQ_FALLING


class RotaryIRQ(Rotary):
    """
    Interrupt driven rotary encoder connected to two GPIO pins.
    """

    def __init__(
        self,
        pin_num_clk,
        pin_num_dt,
        min_val=0,
        max_val=10,
        incr=1,
        reverse=False,
        range_mode=Rotary.RANGE_UNBOUNDED,
        pull_up=False,
        half_step=False,
        invert=False
    ):
        """
        Configure the encoder pins and enable their interrupts.

        :param pin_num_clk: GPIO pin number of the CLK signal.
        :param pin_num_dt: GPIO pin number of the DT signal.
        :param min_val: Lowest value of the range.
        :param max_val: Highest value of the range.
        :param incr: Value change per encoder step.
        :param reverse: If ``True``, the counting direction is reversed.
        :param range_mode: ``RANGE_UNBOUNDED``, ``RANGE_WRAP`` or ``RANGE_BOUNDED``.
        :param pull_up: If ``True``, enable the internal pull-up resistors.
        :param half_step: If ``True``, count every half step.
        :param invert: If ``True``, the CLK and DT signals are inverted.
        """
        super().__init__(min_val, max_val, incr, reverse, range_mode, half_step, invert)

        if pull_up:
            self._pin_clk = Pin(pin_num_clk, Pin.IN, Pin.PULL_UP)
            self._pin_dt = Pin(pin_num_dt, Pin.IN, Pin.PULL_UP)
        else:
            self._pin_clk = Pin(pin_num_clk, Pin.IN)
            self._pin_dt = Pin(pin_num_dt, Pin.IN)

        self._hal_enable_irq()

    def _enable_clk_irq(self):
        """Enable the interrupt on the CLK pin."""
        self._pin_clk.irq(self._process_rotary_pins, IRQ_RISING_FALLING)

    def _enable_dt_irq(self):
        """Enable the interrupt on the DT pin."""
        self._pin_dt.irq(self._process_rotary_pins, IRQ_RISING_FALLING)

    def _disable_clk_irq(self):
        """Disable the interrupt on the CLK pin."""
        self._pin_clk.irq(None, 0)

    def _disable_dt_irq(self):
        """Disable the interrupt on the DT pin."""
        self._pin_dt.irq(None, 0)

    def _hal_get_clk_value(self):
        """Return the current logic level of the CLK pin."""
        return self._pin_clk.value()

    def _hal_get_dt_value(self):
        """Return the current logic level of the DT pin."""
        return self._pin_dt.value()

    def _hal_enable_irq(self):
        """Enable the interrupts on both encoder pins."""
        self._enable_clk_irq()
        self._enable_dt_irq()

    def _hal_disable_irq(self):
        """Disable the interrupts on both encoder pins."""
        self._disable_clk_irq()
        self._disable_dt_irq()

    def _hal_close(self):
        """Release the hardware by disabling the pin interrupts."""
        self._hal_disable_irq()
