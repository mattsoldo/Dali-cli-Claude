#!/usr/bin/env python3
"""
DALI-2 Terminal Application

A text-based terminal app for interacting with a DALI-2 network.
Features:
- Scan DALI bus for devices
- Control brightness and color temperature
- Monitor bus messages
"""

import asyncio
import sys
import signal
from typing import Optional, List, Dict
from datetime import datetime

try:
    from dali.driver.hid import tridonic, hasseb
    from dali.address import GearShort, GearBroadcast, GearGroup
    import dali.gear.general as gg
    from dali.gear.colour import (
        SetTemporaryColourTemperature,
        ColourTemperatureTcStepCooler,
        ColourTemperatureTcStepWarmer,
        tc_kelvin_mirek
    )
    from dali.sequences import QueryDeviceTypes, DALISequenceError
    from dali.frame import ForwardFrame, BackwardFrame, BackwardFrameError
except ImportError:
    print("Error: python-dali library not found.")
    print("Please install it with: pip install python-dali")
    sys.exit(1)


class DALITerminalApp:
    """Main application class for DALI terminal interface"""

    def __init__(self):
        self.driver = None
        self.devices: List[Dict] = []
        self.running = True
        self.monitoring = False
        self.monitor_handle = None

    async def connect_to_bus(self):
        """Connect to the DALI bus"""
        print("\n=== Connect to DALI Bus ===")
        print("Select driver type:")
        print("1. Tridonic DALI-USB")
        print("2. Hasseb DALI Master")
        print("3. Custom device path")

        choice = input("\nEnter choice (1-3): ").strip()

        try:
            if choice == "1":
                device_path = input("Enter device path [/dev/dali/daliusb-*]: ").strip()
                if not device_path:
                    device_path = "/dev/dali/daliusb-*"
                self.driver = tridonic(device_path, glob=True)
            elif choice == "2":
                device_path = input("Enter device path [/dev/dali/hasseb-*]: ").strip()
                if not device_path:
                    device_path = "/dev/dali/hasseb-*"
                self.driver = hasseb(device_path, glob=True)
            elif choice == "3":
                device_path = input("Enter device path: ").strip()
                if not device_path:
                    print("Error: Device path required")
                    return False
                self.driver = tridonic(device_path, glob=True)
            else:
                print("Invalid choice")
                return False

            print("\nConnecting to DALI bus...")
            self.driver.connect()
            await self.driver.connected.wait()
            print("✓ Connected successfully!")
            return True

        except Exception as e:
            print(f"✗ Connection failed: {e}")
            self.driver = None
            return False

    async def scan_bus(self):
        """Scan the DALI bus for all devices"""
        if not self.driver:
            print("Error: Not connected to DALI bus")
            return

        print("\n=== Scanning DALI Bus ===")
        print("Scanning addresses 0-63...")

        self.devices = []

        for addr in range(64):
            # Show progress
            if addr % 8 == 0:
                print(f"  Scanning addresses {addr}-{min(addr+7, 63)}...", end='\r')

            address = GearShort(addr)
            try:
                device_types = await self.driver.run_sequence(
                    QueryDeviceTypes(address)
                )

                # Query current level
                level_response = await self.driver.send(gg.QueryActualLevel(address))
                current_level = level_response.raw_value if level_response.raw_value is not None else "N/A"

                self.devices.append({
                    'address': addr,
                    'device_types': device_types,
                    'current_level': current_level
                })

            except DALISequenceError:
                # No device at this address
                continue
            except Exception as e:
                # Other error - log but continue
                continue

        print("\n")  # Clear progress line

        if self.devices:
            print(f"✓ Found {len(self.devices)} device(s):\n")
            print(f"{'Address':<10} {'Device Types':<40} {'Brightness':<12}")
            print("-" * 65)
            for device in self.devices:
                types_str = str(device['device_types'])[:38]
                level = device['current_level']
                level_str = f"{level}/254" if isinstance(level, int) else level
                print(f"{device['address']:<10} {types_str:<40} {level_str:<12}")
        else:
            print("No devices found on the bus")

    async def show_devices(self):
        """Display discovered devices"""
        if not self.devices:
            print("\nNo devices found. Please scan the bus first.")
            return

        print("\n=== Discovered Devices ===\n")
        print(f"{'Address':<10} {'Device Types':<40} {'Brightness':<12}")
        print("-" * 65)
        for device in self.devices:
            types_str = str(device['device_types'])[:38]
            level = device['current_level']
            level_str = f"{level}/254" if isinstance(level, int) else level
            print(f"{device['address']:<10} {types_str:<40} {level_str:<12}")

    def get_address_from_user(self):
        """Get target address from user input"""
        print("\nSelect target:")
        print("1. Individual device (short address)")
        print("2. Group address")
        print("3. Broadcast (all devices)")

        choice = input("\nEnter choice (1-3): ").strip()

        try:
            if choice == "1":
                addr = int(input("Enter device address (0-63): ").strip())
                if 0 <= addr <= 63:
                    return GearShort(addr)
                else:
                    print("Error: Address must be between 0 and 63")
                    return None
            elif choice == "2":
                addr = int(input("Enter group address (0-15): ").strip())
                if 0 <= addr <= 15:
                    return GearGroup(addr)
                else:
                    print("Error: Group address must be between 0 and 15")
                    return None
            elif choice == "3":
                return GearBroadcast()
            else:
                print("Invalid choice")
                return None
        except ValueError:
            print("Error: Invalid number")
            return None

    async def control_brightness(self):
        """Control device brightness"""
        if not self.driver:
            print("Error: Not connected to DALI bus")
            return

        print("\n=== Control Brightness ===")

        address = self.get_address_from_user()
        if not address:
            return

        print("\nBrightness control:")
        print("1. Set specific level (0-254)")
        print("2. Maximum brightness")
        print("3. Minimum brightness")
        print("4. Turn off")
        print("5. Step up")
        print("6. Step down")

        choice = input("\nEnter choice (1-6): ").strip()

        try:
            if choice == "1":
                level = int(input("Enter brightness level (0-254, 0=off, 254=max): ").strip())
                if 0 <= level <= 254:
                    await self.driver.send(gg.DAPC(address, level))
                    print(f"✓ Set brightness to {level}/254")
                else:
                    print("Error: Level must be between 0 and 254")
            elif choice == "2":
                await self.driver.send(gg.RecallMaxLevel(address))
                print("✓ Set to maximum brightness")
            elif choice == "3":
                await self.driver.send(gg.RecallMinLevel(address))
                print("✓ Set to minimum brightness")
            elif choice == "4":
                await self.driver.send(gg.Off(address))
                print("✓ Turned off")
            elif choice == "5":
                await self.driver.send(gg.StepUp(address))
                print("✓ Stepped up")
            elif choice == "6":
                await self.driver.send(gg.StepDown(address))
                print("✓ Stepped down")
            else:
                print("Invalid choice")

        except Exception as e:
            print(f"✗ Error controlling brightness: {e}")

    async def control_color_temperature(self):
        """Control color temperature"""
        if not self.driver:
            print("Error: Not connected to DALI bus")
            return

        print("\n=== Control Color Temperature ===")

        address = self.get_address_from_user()
        if not address:
            return

        print("\nColor temperature control:")
        print("1. Set specific temperature (Kelvin)")
        print("2. Warm white (2700K)")
        print("3. Neutral white (4000K)")
        print("4. Cool white (6500K)")
        print("5. Step warmer")
        print("6. Step cooler")

        choice = input("\nEnter choice (1-6): ").strip()

        try:
            if choice == "1":
                kelvin = int(input("Enter color temperature in Kelvin (2000-10000): ").strip())
                if 2000 <= kelvin <= 10000:
                    await self.set_color_temp(address, kelvin)
                    print(f"✓ Set color temperature to {kelvin}K")
                else:
                    print("Error: Temperature must be between 2000K and 10000K")
            elif choice == "2":
                await self.set_color_temp(address, 2700)
                print("✓ Set to warm white (2700K)")
            elif choice == "3":
                await self.set_color_temp(address, 4000)
                print("✓ Set to neutral white (4000K)")
            elif choice == "4":
                await self.set_color_temp(address, 6500)
                print("✓ Set to cool white (6500K)")
            elif choice == "5":
                await self.driver.send(ColourTemperatureTcStepWarmer(address))
                print("✓ Stepped warmer")
            elif choice == "6":
                await self.driver.send(ColourTemperatureTcStepCooler(address))
                print("✓ Stepped cooler")
            else:
                print("Invalid choice")

        except Exception as e:
            print(f"✗ Error controlling color temperature: {e}")
            print("Note: Device may not support color temperature control (DT8 required)")

    async def set_color_temp(self, address, kelvin):
        """Set color temperature in Kelvin"""
        # Convert Kelvin to mirek
        mirek = tc_kelvin_mirek(kelvin)

        # Set DTR registers
        await self.driver.send(gg.DTR1((mirek >> 8) & 0xFF))
        await self.driver.send(gg.DTR0(mirek & 0xFF))

        # Apply temperature
        await self.driver.send(SetTemporaryColourTemperature(address))
        await self.driver.send(gg.EnableDAPCSequence(address))

    def bus_monitor_callback(self, frame):
        """Callback for monitoring bus traffic"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]

        if isinstance(frame, ForwardFrame):
            print(f"[{timestamp}] → Forward: {frame}")
        elif isinstance(frame, BackwardFrameError):
            print(f"[{timestamp}] ← Backward ERROR: {frame}")
        elif isinstance(frame, BackwardFrame):
            value = frame.as_integer
            print(f"[{timestamp}] ← Backward: {frame} (value: {value})")
        else:
            print(f"[{timestamp}] ? Unknown: {frame}")

    async def monitor_bus_traffic(self):
        """Monitor all bus traffic"""
        if not self.driver:
            print("Error: Not connected to DALI bus")
            return

        print("\n=== Monitor Bus Traffic ===")
        print("Monitoring all DALI bus messages...")
        print("Press Ctrl+C to stop monitoring\n")

        # Register callback
        self.monitor_handle = self.driver.bus_traffic.register(self.bus_monitor_callback)
        self.monitoring = True

        try:
            while self.monitoring:
                await asyncio.sleep(0.1)
        except KeyboardInterrupt:
            pass
        finally:
            # Unregister callback
            if self.monitor_handle:
                self.monitor_handle.unregister()
                self.monitor_handle = None
            self.monitoring = False
            print("\n✓ Monitoring stopped")

    def stop_monitoring(self):
        """Stop bus monitoring"""
        self.monitoring = False

    async def show_menu(self):
        """Display main menu and handle user input"""
        while self.running:
            print("\n" + "="*50)
            print("DALI-2 Terminal Application")
            print("="*50)

            if not self.driver:
                print("Status: Not connected")
            else:
                print(f"Status: Connected | Devices found: {len(self.devices)}")

            print("\nMenu:")
            print("1. Connect to DALI bus")
            print("2. Scan for devices")
            print("3. Show discovered devices")
            print("4. Control brightness")
            print("5. Control color temperature")
            print("6. Monitor bus traffic")
            print("7. Disconnect")
            print("0. Exit")

            choice = input("\nEnter choice: ").strip()

            if choice == "0":
                self.running = False
                break
            elif choice == "1":
                await self.connect_to_bus()
            elif choice == "2":
                await self.scan_bus()
            elif choice == "3":
                await self.show_devices()
            elif choice == "4":
                await self.control_brightness()
            elif choice == "5":
                await self.control_color_temperature()
            elif choice == "6":
                await self.monitor_bus_traffic()
            elif choice == "7":
                self.disconnect()
            else:
                print("Invalid choice. Please try again.")

    def disconnect(self):
        """Disconnect from DALI bus"""
        if self.driver:
            # Stop monitoring if active
            if self.monitor_handle:
                self.monitor_handle.unregister()
                self.monitor_handle = None

            self.driver.disconnect()
            self.driver = None
            self.devices = []
            print("✓ Disconnected from DALI bus")
        else:
            print("Not connected")

    async def run(self):
        """Run the application"""
        # Setup signal handler for graceful shutdown
        def signal_handler(sig, frame):
            print("\n\nShutting down...")
            self.running = False
            self.stop_monitoring()

        signal.signal(signal.SIGINT, signal_handler)

        try:
            await self.show_menu()
        finally:
            self.disconnect()
            print("\nGoodbye!")


async def main():
    """Main entry point"""
    app = DALITerminalApp()
    await app.run()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(0)
