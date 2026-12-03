# MIT License (MIT)
# Copyright (c) 2022 Mike Teachman
# https://opensource.org/licenses/MIT

# Platform-independent MicroPython code for the rotary encoder module

# Documentation:
#   https://github.com/MikeTeachman/micropython-rotary

"""
Platform-independent rotary encoder logic.

Decodes the quadrature signal of a rotary encoder with a state machine
(full-step or half-step) and keeps a counter value within a configurable
range. The hardware access (reading pins, enabling interrupts) is provided
by a platform-specific subclass, e.g. ``RotaryIRQ`` in ``rotary_irq_rp2.py``.

Authors:
---------
- Mike Teachman

Docstrings made by Simon Tokarcik
"""

import micropython

_DIR_CW = const(0x10)  # Clockwise step
_DIR_CCW = const(0x20)  # Counter-clockwise step

# Rotary Encoder States
_R_START = const(0x0)
_R_CW_1 = const(0x1)
_R_CW_2 = const(0x2)
_R_CW_3 = const(0x3)
_R_CCW_1 = const(0x4)
_R_CCW_2 = const(0x5)
_R_CCW_3 = const(0x6)
_R_ILLEGAL = const(0x7)

_transition_table = [

    # |------------- NEXT STATE -------------|            |CURRENT STATE|
    # CLK/DT    CLK/DT     CLK/DT    CLK/DT
    #   00        01         10        11
    [_R_START, _R_CCW_1, _R_CW_1,  _R_START],             # _R_START
    [_R_CW_2,  _R_START, _R_CW_1,  _R_START],             # _R_CW_1
    [_R_CW_2,  _R_CW_3,  _R_CW_1,  _R_START],             # _R_CW_2
    [_R_CW_2,  _R_CW_3,  _R_START, _R_START | _DIR_CW],   # _R_CW_3
    [_R_CCW_2, _R_CCW_1, _R_START, _R_START],             # _R_CCW_1
    [_R_CCW_2, _R_CCW_1, _R_CCW_3, _R_START],             # _R_CCW_2
    [_R_CCW_2, _R_START, _R_CCW_3, _R_START | _DIR_CCW],  # _R_CCW_3
    [_R_START, _R_START, _R_START, _R_START]]             # _R_ILLEGAL

_transition_table_half_step = [
    [_R_CW_3,            _R_CW_2,  _R_CW_1,  _R_START],
    [_R_CW_3 | _DIR_CCW, _R_START, _R_CW_1,  _R_START],
    [_R_CW_3 | _DIR_CW,  _R_CW_2,  _R_START, _R_START],
    [_R_CW_3,            _R_CCW_2, _R_CCW_1, _R_START],
    [_R_CW_3,            _R_CW_2,  _R_CCW_1, _R_START | _DIR_CW],
    [_R_CW_3,            _R_CCW_2, _R_CW_3,  _R_START | _DIR_CCW],
    [_R_START,           _R_START, _R_START, _R_START],
    [_R_START,           _R_START, _R_START, _R_START]]

_STATE_MASK = const(0x07)
_DIR_MASK = const(0x30)


def _wrap(value, incr, lower_bound, upper_bound):
    """
    Add ``incr`` to ``value`` and wrap the result around the given range.

    :param value: Current value.
    :param incr: Increment (may be negative).
    :param lower_bound: Lowest allowed value (inclusive).
    :param upper_bound: Highest allowed value (inclusive).
    :return: New value within ``lower_bound`` and ``upper_bound``.
    """
    range = upper_bound - lower_bound + 1
    value = value + incr

    if value < lower_bound:
        value += range * ((lower_bound - value) // range + 1)

    return lower_bound + (value - lower_bound) % range


def _bound(value, incr, lower_bound, upper_bound):
    """
    Add ``incr`` to ``value`` and clamp the result to the given range.

    :param value: Current value.
    :param incr: Increment (may be negative).
    :param lower_bound: Lowest allowed value (inclusive).
    :param upper_bound: Highest allowed value (inclusive).
    :return: New value within ``lower_bound`` and ``upper_bound``.
    """
    return min(upper_bound, max(lower_bound, value + incr))


def _trigger(rotary_instance):
    """
    Call all listeners registered on a rotary encoder instance.

    :param rotary_instance: ``Rotary`` object whose listeners are called.
    """
    for listener in rotary_instance._listener:
        listener()


class Rotary(object):
    """
    Base class of a rotary encoder with a counter value.

    The value changes by ``incr`` for every detected step. The behavior at the
    ends of the range is selected by ``range_mode``: ``RANGE_UNBOUNDED`` (no
    limits), ``RANGE_WRAP`` (wraps around) or ``RANGE_BOUNDED`` (clamped).
    Subclasses must implement the ``_hal_*`` methods that access the hardware.
    """

    RANGE_UNBOUNDED = const(1)
    RANGE_WRAP = const(2)
    RANGE_BOUNDED = const(3)

    def __init__(self, min_val, max_val, incr, reverse, range_mode, half_step, invert):
        """
        Initialize the encoder state; the initial value is ``min_val``.

        :param min_val: Lowest value of the range.
        :param max_val: Highest value of the range.
        :param incr: Value change per encoder step.
        :param reverse: If ``True``, the counting direction is reversed.
        :param range_mode: ``RANGE_UNBOUNDED``, ``RANGE_WRAP`` or ``RANGE_BOUNDED``.
        :param half_step: If ``True``, count every half step (encoders with
                          one step per two signal transitions).
        :param invert: If ``True``, the CLK and DT signals are inverted.
        """
        self._min_val = min_val
        self._max_val = max_val
        self._incr = incr
        self._reverse = -1 if reverse else 1
        self._range_mode = range_mode
        self._value = min_val
        self._state = _R_START
        self._half_step = half_step
        self._invert = invert
        self._listener = []

    def set(self, value=None, min_val=None, incr=None,
            max_val=None, reverse=None, range_mode=None):
        """
        Change the value and/or the configuration of the encoder.

        Only the arguments that are not ``None`` are changed. The decoder
        state machine is reset.

        :param value: New counter value.
        :param min_val: New lowest value of the range.
        :param incr: New value change per step.
        :param max_val: New highest value of the range.
        :param reverse: New direction (``True`` = reversed).
        :param range_mode: New range mode.
        """
        # disable DT and CLK pin interrupts
        self._hal_disable_irq()

        if value is not None:
            self._value = value
        if min_val is not None:
            self._min_val = min_val
        if max_val is not None:
            self._max_val = max_val
        if incr is not None:
            self._incr = incr
        if reverse is not None:
            self._reverse = -1 if reverse else 1
        if range_mode is not None:
            self._range_mode = range_mode
        self._state = _R_START

        # enable DT and CLK pin interrupts
        self._hal_enable_irq()

    def value(self):
        """
        Get the current counter value.

        :return: Current value.
        """
        return self._value

    def reset(self):
        """Set the counter value to 0."""
        self._value = 0

    def close(self):
        """Release the hardware (disable the pin interrupts)."""
        self._hal_close()

    def add_listener(self, l):
        """
        Register a callback that is called whenever the value changes.

        :param l: Function without arguments.
        """
        self._listener.append(l)

    def remove_listener(self, l):
        """
        Remove a previously registered callback.

        :param l: Function that was passed to ``add_listener``.
        :raises ValueError: If ``l`` is not a registered listener.
        """
        if l not in self._listener:
            raise ValueError('{} is not an installed listener'.format(l))
        self._listener.remove(l)

    def _process_rotary_pins(self, pin):
        """
        Pin interrupt handler: decode the CLK/DT signals and update the value.

        :param pin: Pin that triggered the interrupt (unused).
        """
        old_value = self._value
        clk_dt_pins = (self._hal_get_clk_value() <<
                       1) | self._hal_get_dt_value()

        if self._invert:
            clk_dt_pins = ~clk_dt_pins & 0x03

        # Determine next state
        if self._half_step:
            self._state = _transition_table_half_step[self._state &
                                                      _STATE_MASK][clk_dt_pins]
        else:
            self._state = _transition_table[self._state &
                                            _STATE_MASK][clk_dt_pins]
        direction = self._state & _DIR_MASK

        incr = 0
        if direction == _DIR_CW:
            incr = self._incr
        elif direction == _DIR_CCW:
            incr = -self._incr

        incr *= self._reverse

        if self._range_mode == self.RANGE_WRAP:
            self._value = _wrap(
                self._value,
                incr,
                self._min_val,
                self._max_val)
        elif self._range_mode == self.RANGE_BOUNDED:
            self._value = _bound(
                self._value,
                incr,
                self._min_val,
                self._max_val)
        else:
            self._value = self._value + incr

        try:
            if old_value != self._value and len(self._listener) != 0:
                _trigger(self)
        except:
            pass
