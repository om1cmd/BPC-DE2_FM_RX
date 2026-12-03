"""
MicroPython driver for the Silicon Labs Si4703 FM tuner with RDS support.

The driver talks to the chip over I2C (2-wire mode, address 0x10) and
provides tuning, seeking, volume control, signal strength (RSSI) readout
and decoding of RDS data (station name, RadioText, PI code, program type).

Example
-------
.. code-block:: python

    from machine import I2C, Pin
    from radio_module import Radio

    i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=100_000)
    radio = Radio(i2c, Pin(22, Pin.OUT))
    radio.Init()

    radio.SetChannel(974)        # 97.4 MHz
    print(radio.GetRSSI())
    info = radio.ReadRDS(8000)
    print(info['ps'], info['rt'])

Authors:
---------
- Chi Zhang, original version
- Marek Micka, addition of GetRSSI method
- Simon Tokarcik, addition of RDS related methods, docstrings, translation of original comments to english by Claude AI
"""

import time


class Radio:
    """
    Driver for the Si4703 FM tuner connected to an I2C bus.

    All 16 chip registers are mirrored in ``self.registers``. A register
    is modified in that list first and then written to the chip with
    ``WriteRegisters``.
    """

    # Register names
    REG_DEVICEID =       0x00
    REG_CHIPID =         0x01
    REG_POWERCFG =       0x02
    REG_CHANNEL =        0x03
    REG_SYSCONFIG1 =     0x04
    REG_SYSCONFIG2 =     0x05
    REG_SYSCONFIG3 =     0x06
    REG_TEST1 =          0x07
    REG_TEST2 =          0x08 # Reserved register, read it before writing if you modify it.
    REG_BOOTCONFIG =     0x09 # Reserved register, read it before writing if you modify it.
    REG_STATUSRSSI =     0x0A
    REG_READCHAN =       0x0B
    REG_RDSA =           0x0C
    REG_RDSB =           0x0D
    REG_RDSC =           0x0E
    REG_RDSD =           0x0F

    # Register 0x02 - POWERCFG
    SI4703_SMUTE =          15
    SI4703_DMUTE =          14
    SI4703_SKMODE =         10
    SI4703_SEEKUP =         9
    SI4703_SEEK =           8
    SI4703_DISABLE =        6
    SI4703_ENABLE =         0

    # Register 0x03 - CHANNEL
    SI4703_TUNE =           15

    # Register 0x04 - SYSCONFIG1
    SI4703_RDSIEN =         15
    SI4703_STCIEN =         14
    SI4703_RDS =            12
    SI4703_DE =             11
    SI4703_AGCD =           10
    SI4703_BLNDADJ =        6
    SI4703_GPIO3 =          4
    SI4703_GPIO2 =          2
    SI4703_GPIO1 =          0

    # Register 0x05 - SYSCONFIG2
    SI4703_SEEKTH =         8
    SI4703_SPACE1 =         5
    SI4703_SPACE0 =         4
    SI4703_VOLUME_MASK =    0x000F

    # Register 0x06 - SYSCONFIG3
    SI4703_SKSNR =          4
    SI4703_SKCNT =          0

    # Register 0x07 - TEST1
    SI4703_AHIZEN =         14
    SI4703_XOSCEN =         15

    # Register 0x0A - STATUSRSSI
    SI4703_RDSR =           15
    SI4703_STC =            14
    SI4703_SFBL =           13
    SI4703_AFCRL =          12
    SI4703_RDSS =           11
    SI4703_STEREO =         8

    # Register 0x0B - READCHAN
    SI4703_READCHAN_MASK =  0x03FF

    # RDS constants
    # Register RDSB
    SI4703_GROUPTYPE_OFFST = 11
    SI4703_TP_OFFST =       10
    SI4703_TA_OFFST =       4
    SI4703_MS_OFFST =       3
    SI4703_TYPE0_INDEX_MASK = 0x0003
    SI4703_TYPE2_INDEX_MASK = 0x000F

    SI4703_SEEK_DOWN =      0
    SI4703_SEEK_UP =        1

    def __init__(this,i2c,rstPin):
        """
        Create the driver instance. The chip is not touched until ``Init``.

        :param i2c: Initialized ``machine.I2C`` object. The bus may be shared
                    with other devices, but the Si4703 does not support an
                    I2C clock above 400 kHz.
        :param rstPin: ``machine.Pin`` (output) connected to the RST pin of
                       the Si4703.
        """
        this.i2c=i2c            # The I2C bus may be shared, but the Si4703 does not support clocks above 400 kHz
        this.address=0x10
        this.resetPin=rstPin

        this.registers = [0] * 16
        this.rds_ps = [0x20] * 8    # Program Service name (8 characters)
        this.rds_rt = [0x20] * 64   # RadioText (64 characters)
        this.rds_pi = 0             # Program Identification code
        this.rds_pty = 0            # Program Type
        this.rds_rt_ab = -1         # Last value of the RadioText A/B flag

    def ReadRegisters(this):
        """
        Read all 16 registers from the chip into ``self.registers``.
        """
        # The Si4703 datasheet describes 16 registers of 2 bytes each, but they
        # can only be read all at once (not individually), and the 4 RDS-related
        # registers come first in the data stream.

        # Pre-allocate a buffer for 16 two-byte registers
        i2cReadBytes = [0] * 32

        # Read all 32 bytes into the buffer in one transfer
        i2cReadBytes = this.i2c.readfrom(this.address, 32)

        # The stream starts with register 0x0A (the status and RDS registers),
        # followed by registers 0x00 to 0x09, so the index wraps around after 0x0F.
        regIndex = 0x0A
        for i in range(0,16):
            this.registers[regIndex] = (i2cReadBytes[i*2] * 256) + i2cReadBytes[(i*2)+1]
            regIndex += 1
            if regIndex == 0x10:
                regIndex = 0

    def WriteRegisters(this):
        """
        Write the writable registers (0x02 to 0x07) from ``self.registers``
        to the chip.
        """
        # A write always starts at register 0x02, so no register address is sent.
        # The first 2 registers (device information) and the last 8 registers
        # (2 reserved, 2 read-only status and 4 RDS registers) are read-only,
        # so only 6 registers are written in one transfer.

        i2cWriteBytes = [0] * 12
        WriteBuffer = bytearray(12)

        for i in range(0,6):
            # Split each 2-byte register into 2 single bytes
            i2cWriteBytes[i*2], i2cWriteBytes[(i*2)+1] = divmod(this.registers[i+2], 0x100)

        for i in range(0,12):
            WriteBuffer[i] = i2cWriteBytes[i]

        this.i2c.writeto(this.address, WriteBuffer)

    def Init(this):
        """
        Reset and power up the chip, enable RDS and set the default
        configuration (50 us de-emphasis, 100 kHz channel spacing, minimum
        volume, unmuted).
        """
        # To use the 2-wire mode of the Si4703, SEN must be high and SDA low
        # while the chip is reset.
        # Common Si4703 modules already pull SEN high, and SDA is low before a
        # transfer starts, so the chip only needs to be reset when powering up.
        # Without the reset the Si4703 cannot be found on the I2C bus after the
        # bus is initialized.
        # When designing your own circuit, make sure the related pins are
        # pulled up with resistors.

        # As described in the datasheet: hold RST low for 100 ms, then set it
        # high. After that the device at address 0x10 appears on an I2C scan.
        this.resetPin.off()
        time.sleep_ms(100)
        this.resetPin.on()

        # After the reset the registers can be read and written even before
        # the chip starts working.
        this.ReadRegisters()
        # According to the datasheet the oscillator must be configured before
        # the chip starts working.
        # Common Si4703 modules use an external 32.768 kHz crystal.
        # After enabling the oscillator, wait until it stabilizes.
        this.registers[this.REG_TEST1] |= (1<<this.SI4703_XOSCEN)
        this.WriteRegisters() # Write all registers back.
        time.sleep(0.5) # Wait for the oscillator to stabilize (0.5 s).

        this.ReadRegisters() # Read all registers
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_DMUTE)  # Disable mute
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_ENABLE) # Start the Si4703

        this.registers[this.REG_SYSCONFIG1] |= (1<<this.SI4703_RDS) # Enable RDS
        this.registers[this.REG_SYSCONFIG1] |= (1<<this.SI4703_DE) # Set de-emphasis to 50 us (China/Europe standard)
        this.registers[this.REG_SYSCONFIG2] |= (1<<this.SI4703_SPACE0) # Set channel spacing to 100 kHz (China/Europe standard)
        this.registers[this.REG_SYSCONFIG2] &= 0xFFF0 # Clear the volume bits
        this.registers[this.REG_SYSCONFIG2] |= 0x0001 # Set the minimum volume
        this.WriteRegisters() # Write all registers back.

        time.sleep(.11) # Start-up takes some time, wait 0.11 s as required by the datasheet

    def ShutDown(this):
        """
        Put the chip into power-down mode.
        """
        # According to the datasheet, powering down requires both the ENABLE
        # and DISABLE bits of register 0x02 to be set to 1.
        this.ReadRegisters()
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_ENABLE)
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_DISABLE)
        this.WriteRegisters() # Update

    def printInfo(this):
        """
        Print the chip family, device type and revision to the console.
        """
        this.ReadRegisters()
        pn,mfgid=divmod(this.registers[this.REG_DEVICEID],0x1000)
        rev,other=divmod(this.registers[this.REG_CHIPID],0b10000000000)
        dev,firmware=divmod(other,0b1000000)
        if pn==0x1 and mfgid==0x242:
            print('Silicon Laboratories Si4700/01/02/03')
        if dev==0x9: print('Si4703')
        if dev==0x8: print('Si4701')
        if dev==0x1: print('Si4702')
        if dev==0x0: print('Si4700')

        version=''
        if rev==0x2: version+='B'
        if rev==0x3: version+='C'
        version+=str(firmware)
        print(version)

    def SetChannel(this,channel):
        """
        Tune to a frequency and wait until tuning is complete.

        The RDS data of the previous station is cleared.

        :param channel: Frequency in units of 100 kHz, i.e. the frequency in
                        MHz multiplied by 10 (e.g. ``974`` for 97.4 MHz).
        """
        # The channel argument is a non-negative integer: the desired frequency
        # multiplied by 10, e.g. 97.4 MHz is passed as 974.
        # Bits [7:6] of register 0x05 select the band; the default 00 is the
        # 87.5-108 MHz band (Europe/USA).
        # Bits [9:0] of register 0x03 hold the channel number, i.e. the number
        # of channel steps from the start of the band, so the start of the band
        # (875) must be subtracted, e.g. 974 - 875.
        newChannel = channel - 875 # e.g. 973 - 875 = 98
        this.ReadRegisters()
        this.registers[this.REG_CHANNEL] &= 0xFE00 # Clear bits [9:0] first
        this.registers[this.REG_CHANNEL] |= newChannel; # Set the new value
        this.registers[this.REG_CHANNEL] |= (1<<this.SI4703_TUNE); # Set the TUNE bit
        this.WriteRegisters()

        # The Si4703 GPIO is not used as a "tuning complete" interrupt pin, so
        # the STC bit of register 0x0A has to be polled until it is set.
        # Once tuning is complete, the TUNE bit of register 0x03 must be cleared.
        while True:
            this.ReadRegisters()
            if( (this.registers[this.REG_STATUSRSSI] & (1<<this.SI4703_STC)) != 0): break #tuning complete
        this.ReadRegisters()
        this.registers[this.REG_CHANNEL] &= ~(1<<this.SI4703_TUNE) #Clear the tune after a tune has completed
        this.WriteRegisters()
        this.ClearRDS() # New station, so the old RDS data is no longer valid

    def GetChannel(this):
        """
        Read the currently tuned frequency from the chip.

        Mainly useful to find out which frequency a seek has stopped at.

        :return: Frequency in units of 100 kHz (e.g. ``974`` for 97.4 MHz).
        """
        # Read bits [9:0] of register 0x0B (READCHAN) and convert them to a frequency.
        this.ReadRegisters()
        return ((this.registers[this.REG_READCHAN] & this.SI4703_READCHAN_MASK) + 875) # Mask out everything but the lower 10 bits

    def SetVolume(this,volume):
        """
        Set the output volume.

        :param volume: Volume level from 0 (minimum) to 15 (maximum). Values
                       outside this range are clamped.
        """
        # The volume is stored in bits [3:0] of register 0x05.
        this.ReadRegisters()
        if(volume < 0): volume = 0
        if(volume > 15): volume = 15
        this.registers[this.REG_SYSCONFIG2] &= 0xFFF0 # Clear the volume bits
        this.registers[this.REG_SYSCONFIG2] |= volume # Set the new volume
        this.WriteRegisters()

    def GetVolume(this):
        """
        Read the current volume.

        :return: Volume level from 0 to 15.
        """
        this.ReadRegisters()
        return (this.registers[this.REG_SYSCONFIG2] & this.SI4703_VOLUME_MASK)

    def SeekUp(this):
        """
        Seek the next station towards higher frequencies.
        """
        # Pass 1 to Seek to search towards higher frequencies
        this.Seek(this.SI4703_SEEK_UP)

    def SeekDown(this):
        """
        Seek the next station towards lower frequencies.
        """
        # Pass 0 to Seek to search towards lower frequencies
        this.Seek(this.SI4703_SEEK_DOWN)

    def Seek(this,seekDirection):
        """
        Seek the next station and wait until the seek is complete.

        The seek stops at the band limit (it does not wrap around). The RDS
        data of the previous station is cleared. Use ``GetChannel`` to read
        the frequency that was found.

        :param seekDirection: ``SI4703_SEEK_UP`` (1) or ``SI4703_SEEK_DOWN`` (0).
        """
        this.ReadRegisters()
        # Set the seek mode: SKMODE = 1 stops at the band limit instead of
        # wrapping around to the other end of the band
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_SKMODE)
        # Set the seek direction according to the argument
        if(seekDirection == this.SI4703_SEEK_DOWN):
            this.registers[this.REG_POWERCFG] &= ~(1<<this.SI4703_SEEKUP)
        else:
            this.registers[this.REG_POWERCFG] |= 1<<this.SI4703_SEEKUP
        # Set the SEEK bit to start the search
        this.registers[this.REG_POWERCFG] |= (1<<this.SI4703_SEEK)
        this.WriteRegisters() #Seeking will now start

        # As with tuning, poll the STC bit to find out when the seek is complete.
        while True:
            this.ReadRegisters()
            if( (this.registers[this.REG_STATUSRSSI] & (1<<this.SI4703_STC)) != 0):
                break
        this.ReadRegisters()
        this.registers[this.REG_POWERCFG] &= ~(1<<this.SI4703_SEEK) # Clear the SEEK bit once the seek is complete.
        this.WriteRegisters()
        this.ClearRDS() # New station, so clear the RDS data

    def GetRSSI(this):
        """
        Read the received signal strength.

        :return: RSSI in dBuV (bits [7:0] of register 0x0A). Typically 0 to
                 75; the higher the value, the stronger the signal.
        """
        this.ReadRegisters()
        return this.registers[this.REG_STATUSRSSI] & 0x00FF

    def EnableRDS(this, enable=True):
        """
        Enable or disable RDS reception.

        :param enable: ``True`` to enable RDS, ``False`` to disable it.
        """
        # RDS is controlled by the RDS bit of register SYSCONFIG1.
        this.ReadRegisters()
        if enable:
            this.registers[this.REG_SYSCONFIG1] |= (1<<this.SI4703_RDS)
        else:
            this.registers[this.REG_SYSCONFIG1] &= ~(1<<this.SI4703_RDS)
        this.WriteRegisters()

    def ClearRDS(this):
        """
        Clear all stored RDS data (called automatically after retuning).
        """
        for i in range(8):
            this.rds_ps[i] = 0x20
        for i in range(64):
            this.rds_rt[i] = 0x20
        this.rds_pi = 0
        this.rds_pty = 0
        this.rds_rt_ab = -1

    def RdsUpdate(this, max_err=1):
        """
        Process one RDS group if a new one is ready.

        Checks the RDSR flag and, if a new group is available, decodes it and
        stores the result in ``rds_ps``, ``rds_rt``, ``rds_pi`` and
        ``rds_pty``. Groups 0A/0B (station name, PS) and 2A/2B (RadioText) are
        decoded. The Si4703 receives a new group roughly every 40 ms, so there
        is no point in calling this method more often.

        :param max_err: Highest accepted block error rate of each block:
                        0 = no errors, 1 = 1-2 corrected errors,
                        2 = 3-5 corrected errors, 3 = uncorrectable.
        :return: ``True`` if a valid group was processed, otherwise ``False``.
        """
        this.ReadRegisters()
        status = this.registers[this.REG_STATUSRSSI]
        if (status & (1<<this.SI4703_RDSR)) == 0:
            return False                      # No new group

        # BLERA is in STATUSRSSI [10:9], BLERB/C/D in READCHAN [15:14], [13:12], [11:10]
        readchan = this.registers[this.REG_READCHAN]
        blera = (status >> 9) & 0x03
        blerb = (readchan >> 14) & 0x03
        blerc = (readchan >> 12) & 0x03
        blerd = (readchan >> 10) & 0x03
        if blera > max_err or blerb > max_err or blerc > max_err or blerd > max_err:
            return False                      # Group is too corrupted

        rdsa = this.registers[this.REG_RDSA]
        rdsb = this.registers[this.REG_RDSB]
        rdsc = this.registers[this.REG_RDSC]
        rdsd = this.registers[this.REG_RDSD]

        this.rds_pi = rdsa
        this.rds_pty = (rdsb >> 5) & 0x1F
        # Group type including the version bit (B0): 0=0A, 1=0B, 4=2A, 5=2B
        group = rdsb >> this.SI4703_GROUPTYPE_OFFST

        if group == 0 or group == 1:
            # Group 0: station name (PS), 2 characters in block D
            idx = rdsb & this.SI4703_TYPE0_INDEX_MASK
            this.rds_ps[idx*2] = rdsd >> 8
            this.rds_ps[idx*2 + 1] = rdsd & 0xFF

        elif group == 4:
            # Group 2A: RadioText, 4 characters (blocks C + D)
            ab = (rdsb >> 4) & 0x01
            if ab != this.rds_rt_ab:          # A/B flag changed = new text
                this.rds_rt_ab = ab
                for i in range(64):
                    this.rds_rt[i] = 0x20
            idx = rdsb & this.SI4703_TYPE2_INDEX_MASK
            this.rds_rt[idx*4] = rdsc >> 8
            this.rds_rt[idx*4 + 1] = rdsc & 0xFF
            this.rds_rt[idx*4 + 2] = rdsd >> 8
            this.rds_rt[idx*4 + 3] = rdsd & 0xFF

        elif group == 5:
            # Group 2B: RadioText, 2 characters (block D)
            ab = (rdsb >> 4) & 0x01
            if ab != this.rds_rt_ab:
                this.rds_rt_ab = ab
                for i in range(64):
                    this.rds_rt[i] = 0x20
            idx = rdsb & this.SI4703_TYPE2_INDEX_MASK
            this.rds_rt[idx*2] = rdsd >> 8
            this.rds_rt[idx*2 + 1] = rdsd & 0xFF

        return True

    @staticmethod
    def _rds_to_str(data):
        """
        Convert a list of RDS character codes to a printable string.

        Non-printable characters are replaced with spaces and a carriage
        return (end of RadioText) terminates the string.

        :param data: List of character codes.
        :return: Text with leading and trailing whitespace removed.
        """
        out = ''
        for c in data:
            if c == 0x0D:                     # End of RadioText
                break
            out += chr(c) if 0x20 <= c < 0x7F else ' '
        return out.strip()

    def GetPS(this):
        """
        Get the station name received so far.

        :return: Program Service name, e.g. ``'RADIO 1'`` (empty if nothing
                 has been received).
        """
        return this._rds_to_str(this.rds_ps)

    def GetRT(this):
        """
        Get the RadioText received so far.

        :return: RadioText of up to 64 characters (empty if nothing has been
                 received).
        """
        return this._rds_to_str(this.rds_rt)

    def ReadRDS(this, timeout_ms=5000):
        """
        Receive RDS data for a limited time and return what was decoded.

        Finishes early once the whole station name (PS) and a RadioText have
        been received. If the station does not transmit RDS, the strings are
        empty and the PI code is 0.

        :param timeout_ms: Maximum time to wait in milliseconds. Defaults to 5000.
        :return: Dictionary ``{'pi': int, 'pty': int, 'ps': str, 'rt': str}``.
        """
        this.EnableRDS(True)
        start = time.ticks_ms()
        ps_seen = 0   # Bit mask of received PS character pairs (4 pairs)
        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
            if this.RdsUpdate():
                if ps_seen != 0x0F:
                    ps_seen = 0
                    for i in range(4):
                        if this.rds_ps[i*2] != 0x20 or this.rds_ps[i*2+1] != 0x20:
                            ps_seen |= (1<<i)
                if ps_seen == 0x0F and this.GetRT() != '':
                    break
            time.sleep_ms(40)
        return {
            'pi': this.rds_pi,
            'pty': this.rds_pty,
            'ps': this.GetPS(),
            'rt': this.GetRT(),
        }
