# DALI-2 Terminal Application

A text-based terminal application for interacting with a DALI-2 lighting control network.

## Features

- **Scan DALI Bus**: Automatically discover all devices on the bus (addresses 0-63)
- **Control Brightness**: Set brightness levels (0-254) for individual devices, groups, or all devices
- **Control Color Temperature**: Set color temperature in Kelvin for DT8-compatible LED drivers
- **Monitor Bus Traffic**: Real-time monitoring of all DALI bus messages
- **Interactive Menu**: Easy-to-use text-based interface

## Requirements

- Python 3.7 or later
- python-dali library
- Compatible DALI hardware interface (see Supported Hardware below)

## Installation

1. Clone or download this repository

2. Install dependencies:
```bash
pip install -r requirements.txt
```

Or install directly:
```bash
pip install python-dali
```

## Supported Hardware

The application supports multiple DALI USB interfaces:

- **Tridonic DALI-USB** devices
- **Hasseb DALI Master** devices
- Other compatible DALI interfaces

Typical device paths:
- Linux: `/dev/dali/daliusb-*` or `/dev/ttyUSB0`
- You can specify custom paths when connecting

## Usage

### Running the Application

```bash
python dali_terminal.py
```

Or make it executable:
```bash
chmod +x dali_terminal.py
./dali_terminal.py
```

### Menu Options

1. **Connect to DALI bus**
   - Select your hardware driver type (Tridonic, Hasseb, or custom)
   - Enter the device path (or use defaults)
   - Wait for connection confirmation

2. **Scan for devices**
   - Scans all 64 possible addresses
   - Displays found devices with their types and current brightness
   - Updates the device list for control operations

3. **Show discovered devices**
   - Displays a table of all previously discovered devices
   - Shows address, device types, and current brightness level

4. **Control brightness**
   - Select target: individual device, group, or broadcast (all)
   - Choose brightness control method:
     - Set specific level (0-254, where 0=off, 254=maximum)
     - Maximum brightness
     - Minimum brightness
     - Turn off
     - Step up/down

5. **Control color temperature**
   - Select target: individual device, group, or broadcast (all)
   - Choose temperature control method:
     - Set specific temperature in Kelvin (2000-10000K)
     - Preset: Warm white (2700K)
     - Preset: Neutral white (4000K)
     - Preset: Cool white (6500K)
     - Step warmer/cooler
   - **Note**: Requires DT8-compatible LED drivers

6. **Monitor bus traffic**
   - Real-time display of all DALI bus messages
   - Shows forward frames (commands) and backward frames (responses)
   - Press Ctrl+C to stop monitoring

7. **Disconnect**
   - Safely disconnect from the DALI bus

0. **Exit**
   - Close the application

## Usage Examples

### Basic Workflow

1. Connect to your DALI interface
2. Scan the bus to discover all devices
3. Control individual devices or groups:
   - Set brightness to 50%: enter level 127
   - Set warm white: select 2700K
4. Monitor bus traffic to see all communication

### Addressing

The application supports three types of addressing:

- **Individual Device (Short Address)**: Control a specific device (0-63)
- **Group Address**: Control all devices in a group (0-15)
- **Broadcast**: Control all devices on the bus simultaneously

### Color Temperature

Color temperature is specified in Kelvin (K):
- **2700K**: Warm white (similar to incandescent bulbs)
- **4000K**: Neutral white (similar to fluorescent tubes)
- **6500K**: Cool white (similar to daylight)

Valid range: 2000K - 10000K (depending on driver capabilities)

## Troubleshooting

### Connection Issues

If you can't connect to the DALI bus:

1. Check device permissions:
   ```bash
   ls -l /dev/ttyUSB* /dev/dali/*
   ```

2. Add your user to the dialout group (Linux):
   ```bash
   sudo usermod -a -G dialout $USER
   ```
   Then log out and log back in.

3. Verify your DALI interface is connected:
   ```bash
   lsusb  # Look for your DALI device
   ```

### No Devices Found

If scanning finds no devices:

- Verify DALI bus wiring is correct
- Check that devices are powered
- Ensure devices have been commissioned (assigned addresses)
- Try a lower scan range or increase timeout

### Color Temperature Not Working

If color temperature control fails:

- Verify your LED drivers support DT8 (color control)
- Check that drivers are properly commissioned
- Some drivers may need to be put in color mode first

## Technical Details

### DALI Brightness Levels

- Range: 0-254
- 0 = Off
- 1 = Minimum brightness
- 254 = Maximum brightness
- 255 = Special (MASK - stops fade)

### Color Temperature (Mirek)

DALI uses "mirek" units internally (micro reciprocal kelvin):
```
mirek = 1,000,000 / kelvin
```

The application handles this conversion automatically.

### Bus Monitoring

Bus monitoring shows:
- **Forward frames**: Commands sent to devices (→)
- **Backward frames**: Responses from devices (←)
- **Errors**: Collision or communication errors
- **Timestamps**: Time of each message

## Library Information

This application uses the [python-dali](https://github.com/sde1000/python-dali) library, which implements the IEC 62386 DALI standard.

## License

This application is provided as-is for use with DALI-2 networks.

## Safety Notes

- Always follow proper electrical safety procedures
- Do not modify DALI bus wiring while powered
- Test control commands on a single device before broadcasting to all devices
- Keep backups of device configurations before making changes