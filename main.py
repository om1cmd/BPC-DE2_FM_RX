"""
FM radio receiver with RDS display.

A Si4703 FM tuner is controlled with a rotary encoder (tuning) and a push
button (seek up). The tuned frequency, the signal strength (RSSI) and the
decoded RDS data (station name and RadioText) are shown on a SH1106 OLED
display. The tuner and the display share one I2C bus.

OLED layout (128x64 pixels, 8x8 font = 16 characters per line)::

    FREQ: 97.4 MHz
    RSSI: 32 dBuV

    PS: RADIO 1
    RadioText line 1
    RadioText line 2
    RadioText line 3
    RadioText line 4

Interrupt handlers only set flags; all I2C communication is done in the
main loop, so the bus is never accessed from two places at once.

Authors:
---------
- Marek Micka
"""

from radio_module import Radio
from machine import I2C, Pin, Timer
from gpio_devices import Button
from rotary_irq_rp2 import RotaryIRQ
from sh1106 import SH1106_I2C
import time


# Display geometry (8x8 built-in font)
CHARS_PER_LINE = 16
RT_MAX_LINES = 4

# How often the RDS registers are polled (the Si4703 delivers a new RDS group roughly every 40 ms, so polling faster is pointless)
RDS_POLL_MS = 40

# How often the screen contents are re-evaluated (and redrawn if changed)
SCREEN_REFRESH_MS = 250

# Flags set from interrupt context and consumed in the main loop
screen_refresh_due = False
encoder_changed_value = False
seek_button_pressed = False


def encoder_handler():
    """Rotary encoder listener: signal that the encoder value has changed."""
    global encoder_changed_value
    encoder_changed_value = True


def timer_handler(timer):
    """
    Periodic timer callback: signal that the screen should be refreshed.

    :param timer: Timer instance that triggered the callback.
    """
    global screen_refresh_due
    screen_refresh_due = True


def seek_button_handler(pin):
    """
    Seek button interrupt: signal that the button has been pressed.

    :param pin: Pin that triggered the interrupt.
    """
    global seek_button_pressed
    seek_button_pressed = True


def wrap_text(text, width, max_lines):
    """
    Split text into lines no longer than ``width`` characters.

    Lines are broken at spaces where possible; words longer than ``width``
    are cut. Text that does not fit into ``max_lines`` is truncated.

    :param text: Text to wrap.
    :param width: Maximum number of characters per line.
    :param max_lines: Maximum number of lines to return.
    :return: List of at most ``max_lines`` strings.
    """
    lines = []
    current = ''
    for word in text.split():
        while len(word) > width:
            # Word is longer than a whole line: flush and cut it
            if current:
                lines.append(current)
                current = ''
            lines.append(word[:width])
            word = word[width:]
        if not current:
            current = word
        elif len(current) + 1 + len(word) <= width:
            current += ' ' + word
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines[:max_lines]


def format_frequency(frequency):
    """
    Format a tuner frequency for display.

    :param frequency: Frequency in units of 100 kHz (e.g. ``974``).
    :return: Frequency in MHz as a string (e.g. ``'97.4'``).
    """
    return f'{frequency // 10}.{frequency % 10}'


def oled_draw(oled, frequency, rssi, ps, rt, rds_valid):
    """
    Redraw the whole OLED screen.

    :param oled: ``SH1106_I2C`` display instance.
    :param frequency: Tuned frequency in units of 100 kHz.
    :param rssi: Signal strength in dBuV.
    :param ps: RDS Program Service name (station name), may be empty.
    :param rt: RDS RadioText, may be empty.
    :param rds_valid: ``True`` once at least one RDS group has been received
                      from the current station.
    """
    oled.fill(0)
    oled.text(f'FREQ: {format_frequency(frequency)} MHz', 0, 0)
    oled.text(f'RSSI: {rssi}   dBuV', 0, 8)

    if rds_valid:
        oled.text(f'Radio: {ps}', 0, 20)
        for i, line in enumerate(wrap_text(rt, CHARS_PER_LINE, RT_MAX_LINES)):
            oled.text(line, 0, 28 + i * 9)
    else:
        oled.text('RDS: no data', 0, 20)

    oled.show()


def main():
    """
    Run the radio: tune with the encoder, seek with the button, show RDS.
    """
    global encoder_changed_value, screen_refresh_due, seek_button_pressed

    i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)

    radio = Radio(i2c, Pin(22, Pin.OUT))
    radio.Init()

    oled = SH1106_I2C(i2c)

    timer = Timer(-1)
    timer.init(period=SCREEN_REFRESH_MS,
               mode=Timer.PERIODIC,
               callback=timer_handler)

    seek_button = Button(2)
    seek_button.pin.irq(
            trigger=Pin.IRQ_RISING,
            handler=seek_button_handler
        )

    # set according to your country bandplan
    minimum_frequency = 87.5   # minimum tunable frequency in MHz (lowest supported value is 76)
    maximum_frequency = 108    # maximum tunable frequency in MHz (highest supported value is 108)

    encoder = RotaryIRQ(pin_num_clk=12,
                        pin_num_dt=3,
                        min_val=int(minimum_frequency*10),
                        max_val=int(maximum_frequency*10),
                        reverse=False,
                        half_step=True,
                        range_mode=RotaryIRQ.RANGE_WRAP)

    encoder.add_listener(encoder_handler)

    last_rds_poll = time.ticks_ms()
    last_state = None   # what is currently drawn, to skip redundant redraws
    screen_refresh_due = True   # draw the first frame immediately
    radio.EnableRDS(True)
    radio.SetChannel(951) # default channel
    encoder.set(value=radio.GetChannel())

    try:
        while True:

            if encoder_changed_value:
                encoder_changed_value = False
                radio.SetChannel(encoder.value())   # also clears old RDS data
                screen_refresh_due = True

            if seek_button_pressed:
                seek_button_pressed = False
                radio.SeekUp()                      # also clears old RDS data
                # Keep the encoder in sync with the station found by seek
                encoder.set(value=radio.GetChannel())
                screen_refresh_due = True

            # Collect RDS groups as they arrive
            if time.ticks_diff(time.ticks_ms(), last_rds_poll) >= RDS_POLL_MS:
                last_rds_poll = time.ticks_ms()
                radio.RdsUpdate()

            # Redraw only when something visible has changed
            if screen_refresh_due:
                screen_refresh_due = False
                state = (radio.GetChannel(),
                         radio.GetRSSI(),
                         radio.GetPS(),
                         radio.GetRT(),
                         radio.rds_pi != 0)
                if state != last_state:
                    oled_draw(oled, *state)
                    last_state = state

            time.sleep_ms(10)

    except KeyboardInterrupt:
        print('\nProgram stopped. Exiting...')
        oled.fill(0)
        oled.show()
        oled.poweroff()
        timer.deinit()
        radio.ShutDown()


if __name__ == '__main__':
    main()
