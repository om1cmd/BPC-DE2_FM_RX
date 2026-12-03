"""
Verification of the Si4703 FM tuner.

Prints information about the chip, tunes to a fixed station and prints the
tuned frequency. Press Ctrl+C to stop.

Authors:
---------
- Marek Micka
"""

from radio_module import Radio
from machine import I2C, Pin
import time


def main():
    """Initialize the tuner, tune to a station and wait until Ctrl+C."""
    def channel_info():
        """Print the currently tuned frequency in MHz."""
        channel = radio.GetChannel()
        channel_str = f'Channel: {channel*0.1} MHz'
        print(channel_str)

    radio = Radio(Pin(4, Pin.OUT), Pin(5, Pin.OUT), Pin(22, Pin.OUT))
    radio.Init()

    print('Information about radio module:')
    print(radio.printInfo())
    print('')

    channel_info()
    print('Changing radio channel...')
    radio.SetChannel(931)
    channel_info()

    try:
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        print("\nProgram stopped. Exiting...")
        radio.ShutDown()


if __name__ == '__main__':
    main()