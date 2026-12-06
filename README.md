# BPC-DE2_FM_RX
This is a project for digital electronics course BPC-DE2 on BUT FEEC, FM radio receiver with digital tuning. The project's goal is to create a functional FM radio receiver tuned by rotary encoder. Outputs consist of audio output routed to headphones and information such as frequency and RDS text shown on a OLED display.

FM broadcasts can carry Radio Data System (RDS) data alongside the audio signal. This inaudible digital data can include station information and RadioText, such as the currently playing song or other short messages, which a compatible receiver can decode.

### Sphinx documentation link

[BPC-DE2 FM Receiver](https://om1cmd.github.io/BPC-DE2_FM_RX/)

## Video demonstration
https://github.com/user-attachments/assets/143f2c2b-277d-4b71-9f6d-3a150dbcfe02

## Controls, Inputs and Outputs
### Controls

| Control | Action | Result |
| ------ | ------ | ------ |
| Rotary encoder | Turn clockwise / counter-clockwise | Tunes the radio up / down in 0.1 MHz steps within 87.5-108.0 MHz |
| Seek button (push switch of the rotary encoder) | Press | Seeks the next station towards higher frequencies and stops at the first station with a sufficient signal |
| `Ctrl+C` in the MicroPython console | Press | Stops the program: the display is cleared and switched off and the tuner is powered down |

The tuning range can be changed in [`main.py`](main.py) (`minimum_frequency`, `maximum_frequency`) according to the local bandplan. The direction of rotation and the encoder step mode can be adjusted with the `reverse` and `half_step` parameters of `RotaryIRQ` in [`rotary_irq_rp2.py`](libraries/rotary_encoder/rotary_irq_rp2.py).

### Inputs

| Input | Connected to | Description |
| ------ | ------ | ------ |
| FM broadcast signal | Si4703 | Received by the Si4703 module (headphones serve as an antenna), which also decodes the RDS data |
| Rotary encoder (CLK, DT) | GP12, GP3 | Manual tuning. Both signals generate interrupts |
| Seek button (encoder push switch, SW) | GP2 | Starts the automatic station seek. The pin uses the internal pull-up resistor and a rising-edge interrupt, so the seek starts when the knob is released |

### Outputs

| Output | Connected to | Description |
| ------ | ------ | ------ |
| Audio | Si4703 headphone output | Audio of the tuned station |
| OLED display | I2C, SDA GP4, SCL GP5 | Shows the tuned frequency, signal strength and RDS data |

The Si4703 and the OLED display share one I2C bus (I2C0, 100 kHz). 

## Team members:
- Marek Mička
- Šimon Tokarčík
- Pavel Trojan
- Alexandr Stoljar

## Component list:

| Component | Model | Purpose |
| ------ | -------------- | ------- |
| Microcontroller | [Raspberry Pi Pico W](https://pip-assets.raspberrypi.com/categories/686-raspberry-pi-pico-w/documents/RP-008312-DS-2-pico-w-datasheet.pdf) | Controls the receiver and coordinates its components. |
| I2C FM radio tuner | [Si4703](https://components101.com/sites/default/files/component_datasheet/Si4703-FM-Radio-Tuner-Datasheet.pdf) | Receives FM stations and provides audio and RDS data. |
| I2C OLED display | [SH1106](https://www.displayfuture.com/Display/datasheet/controller/SH1106.pdf) | Displays station and other receiver information. |
| Rotary encoder | [KY-040](https://components101.com/sites/default/files/component_datasheet/KY-04-Rotary-Encoder-Datasheet.pdf) | Lets the user tune the radio. |

## Pin assignment

![Pinout schematic](visualization-graphics/pinout_schematic.png)

The pins above are the ones configured in [`main.py`](main.py). If the wiring is changed, change the pin numbers in `main.main()` accordingly.

| Signal | Pico GPIO | Note |
| ------ | --------- | ---- |
| I2C0 SDA (Si4703 and OLED) | GP4 | Both devices share one I2C bus |
| I2C0 SCL (Si4703 and OLED) | GP5 | Bus clock is 100 kHz; the Si4703 does not support more than 400 kHz |
| Si4703 reset | GP22 | Used during start-up to select the 2-wire (I2C) mode |
| Rotary encoder CLK | GP12 | Interrupt on both edges |
| Rotary encoder DT | GP3 | Interrupt on both edges |
| Encoder push switch SW | GP2 | Internal pull-up; pushing the encoder knob connects the pin to ground |

## Block diagram

![Block diagram](visualization-graphics/block_diagram.png)

## Progression and responsibilities
### Week 1
Git creation, agree on project proposal; component list and pin plan; repository structure, creation of block diagram.

| Person | Responsibility |
| ------ | -------------- |
| Marek Mička | Git creation, component research, experimentation with FM module |
| Šimon Tokarčík | Pinout schematic creation, git maintenance, component research |
| Pavel Trojan | Block diagram creation, component research |
| Alexandr Stoljar | Git maintenance, component research |

### Week 2
Component verification, git updates

| Person | Responsibility |
| ------ | -------------- |
| Marek Mička | Setting up FM module |
| Šimon Tokarčík | Setting up FM module |
| Pavel Trojan | OLED display module verification |
| Alexandr Stoljar | Rotary encoder module verification |

### Week 3
Prototyppe creation, integration into main, git updates

| Person | Responsibility |
| ------ | -------------- |
| Marek Mička | Setting up prototype, git updates, documentation |
| Šimon Tokarčík | Setting up prototype, git updates, documentation |
| Pavel Trojan | Adressing mistakes, git updates, documentation |
| Alexandr Stoljar | Adressing mistakes, git updates, documentation |

### Week 4
Basic functionality achieved, updating FM library for RSSI and RDS, creation of documentation, sphinx research, git updates

| Person | Responsibility |
| ------ | -------------- |
| Marek Mička | Updating FM library for RSSI and RDS, git updates, documentation |
| Šimon Tokarčík | Updating FM library for RSSI and RDS, git updates, documentation |
| Pavel Trojan | Adressing mistakes, documentation |
| Alexandr Stoljar | Sphinx research, git updates, documentation, poster prototype |

### Week 5
Creation of sphinx documentation, updating git documentation, finishing touches, video and poster creation

| Person | Responsibility |
| ------ | -------------- |
| Marek Mička | Finishing touches, video creation |
| Šimon Tokarčík | Local sphinx build, updating git documentation |
| Pavel Trojan | Video creation |
| Alexandr Stoljar | Online sphinx build, poster creation |

## Git structure
Currently proposed repository structure:

```
.
├── .github/workflows/docs.yml
├── component-verification
│   ├── oled-display
│   │   ├── oled.py
│   │   └── oled_proof.jpg
│   ├── radio_Si4703
│   │   ├── console_output.png
│   │   └── radio_verification.py
│   └── rotary-encoder
│       ├── encoder_analyzer_output.png
│       ├── encoder_analyzer_output2.png
│       ├── encoder_test.png
│       └── encoder_test.py
├── docs    # sphinx related files
├── libraries
│   ├── radio_module
│   │   ├── LICENSE.txt
│   │   └── radio_module.py
│   ├── rotary_encoder
│   │   ├── rotary.py
│   │   └── rotary_irq_rp2.py
│   ├── gpio_devices.py
│   └── sh1106.py
├── visualization-graphics
│   ├── block_diagram.png
│   ├── pinout_schematic.png
│   ├── FM_radio_receiver.png
│   └── video_demonstration_720p.mp4
├── .gitignore
├── LICENSE
├── README.md
└── main.py
```

*Git structure may be subject to change*

##  Software Architecture

| Module | Description |
| ------ | ----------- |
| [`main.py`](main.py) | Main program, controls the radio module using the rotary encoder and displays data on OLED display |
| [`radio_module.py`](libraries/radio_module/radio_module.py) | Driver for the Silicon Labs Si4703 FM tuner with RDS support |
| [`rotary.py`](libraries/rotary_encoder/rotary.py) | Platform-independent rotary encoder logic |
| [`rotary_irq_rp2.py`](libraries/rotary_encoder/rotary_irq_rp2.py) | Rotary encoder driver for the Raspberry Pi Pico |
| [`sh1106.py`](libraries/sh1106.py) | Provides an interface for controlling an OLED display using the SH1106 driver |
| [`gpio_devices.py`](libraries/gpio_devices.py) | Management of common input/output components |
| [`oled.py`](component-verification/oled-display/oled.py) | Verification of the SH1106 OLED display |
| [`radio_verification.py`](component-verification/radio_Si4703/radio_verification.py) | Verification of the Si4703 FM tuner |
| [`encoder_test.py`](component-verification/rotary-encoder/encoder_test.py) | Verification of the rotary encoder |

## Timing and Concurrency Plan

| Component | Response / Interval |
| ------ | -------------- |
| Rotary Encoder | Interrupt at event |
| FM Module | Response to event of Rotary Encoder |
| OLED Display | Update once per 250 ms if any changes are found |
| OLED Display | Flag check for rotary encoder event every 10 ms |
| RDS data | Checks for new RDS data once per 40 ms |

## Module verification
### FM Radio module with Si4703
To control the FM module use a [library](libraries/radio_module/radio_module.py) found on github by Chi Zhang. The radio module was successfully verified using the [verification code](component-verification/radio_Si4703/radio_verification.py).

[Link to original repository](https://github.com/bh1rio/micropython-si4703/tree/main?tab=BSD-3-Clause-1-ov-file)

In order to correctly initialize out module, original code had to be modified. Instead of passing I2C object to the constructor of Radio class, we pass I2C SDA and SCL pins to it. Then during radio initialization SDA pin needs to be held low while reset pin is taken high, so that the module initializes in 2-wire I2C mode. After that I2C communication is initialized.

*After further development, issues with the passing of I2C object were resolved and the code was restored*

#### Console output of FM module verification code
![Console output_fm](component-verification/radio_Si4703/console_output.png)

#### RDS data and RSSI
To process RDS data and RSSI new methods GetRSSI, EnableRDS, ClearRDS, RdsUpdate, GetPS, GetRT and ReadRDS were added to the [library](libraries/radio_module/radio_module.py).

### Rotary Encoder
Rotary encoder is controlled by libraries found on Github by Mike Teachman.

[Link to original repository](https://github.com/miketeachman/micropython-rotary/tree/master)

Turning of the rotary encoder was successfully tested using libraries [rotary.py](libraries/rotary_encoder/rotary.py) and [rotary_irq_rp2.py](libraries/rotary_encoder/rotary_irq_rp2.py) along with temporary [verification code](component-verification/rotary-encoder/encoder_test.py). For clockwise turning - the encoder counts upwards, for counter-clockwise turning the encoder counts downwards.

*Note: During testing of the encoder an important constraint has been discovered. Functionality changes depending on the specific rotary encoder used. Majority of a sample of tested encoder incremets value after every second turn. The issue is that some of them to every turn. This can be solved by setting half_step parameter of RotaryIRQ to True/False depending on the specific encoder used.*

#### Console output of encoder verification code
![Console output_encoder](component-verification/rotary-encoder/encoder_test.png)

#### Output of logic analyzer
*The signals from DT and CLK output pins have a phase delay that depends on the direction the encoder is turned. Channel 00 is CLK signal, 01 is DT signal and 02 switch.*
![Logic_analyzer](component-verification/rotary-encoder/encoder_analyzer_output.png)
![Logic_analyzer2](component-verification/rotary-encoder/encoder_analyzer_output2.png)

### OLED Display
To control the OLED display a [library](libraries/sh1106.py) by Shujen Chen et al. and Tomáš Frýza was used.
OLED display was verified using [modified code](component-verification/oled-display/oled.py) originally from [BPC-DE2 course](https://gitlab.fekt.vut.cz/fryza/micropython-course-labs).

#### Picture of verified OLED display
![Picture of OLED](component-verification/oled-display/oled_proof.jpg)

#### Final display structure

```
FREQ: 97.4 MHz        # tuned frequency
RSSI: 32 dBuV         # received signal strength

Radio: RADIO 1        # RDS Program Service name (station name)
RadioText line 1      # RDS RadioText, e.g. the current song,
RadioText line 2      # wrapped to 4 lines of 16 characters
RadioText line 3
RadioText line 4
```

## Poster
<img src="visualization-graphics/FM_radio_receiver.png" width="50%" alt="Picture of the poster">

*Demo version of the poster*

## Local build of Sphinx documentation
Sphinx is located in [`docs/`](docs)
```
pip install -r [your local path]docs\requirements.txt   
# Example: pip install -r C:\Users\anon\github_repos\docs\requirements.txt

[your local path]docs\make html        # Linux / macOS (or .\make.bat html on Windows)
# Example: C:\Users\anon\github_repos\docs\make.bat html
```

## References
### Disclaimer
[Claude AI](https://claude.com/) (model Sonnet 5.5) was used for translating comments to english in [radio_module.py](libraries/radio_module/radio_module.py) and helping with the creation of RDS based methods. It was also used while designing Sphinx documentation structure.

### Datasheets
- [Raspberry Pi Pico W datasheet](https://pip-assets.raspberrypi.com/categories/686-raspberry-pi-pico-w/documents/RP-008312-DS-2-pico-w-datasheet.pdf)
- [Si4703 FM radio tuner datasheet](https://components101.com/sites/default/files/component_datasheet/Si4703-FM-Radio-Tuner-Datasheet.pdf)
- [SH1106 datasheet](https://www.displayfuture.com/Display/datasheet/controller/SH1106.pdf)
- [KY-040 datasheet](https://components101.com/sites/default/files/component_datasheet/KY-04-Rotary-Encoder-Datasheet.pdf)

### Libraries
- [MicroPython Si4703 library by Chi Zhang](https://github.com/bh1rio/micropython-si4703/tree/main)
- [MicroPython rotary encoder libraries by Mike Teachman](https://github.com/miketeachman/micropython-rotary/tree/master)
- [MicroPython basic GPIO devices library by Tomáš Frýza](https://gitlab.fekt.vut.cz/fryza/micropython-course-labs/-/blob/main/examples/_modules/gpio_devices.py)
- [SH1106 library by Shujen Chen et al. and Tomáš Frýza](https://gitlab.fekt.vut.cz/fryza/micropython-course-labs/-/blob/main/examples/_modules/sh1106.py)
