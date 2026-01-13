#!/usr/bin/env python
"""
requires pyusb, which should be pippable
SUBSYSTEM=="usb", ATTR{idVendor}=="1209", ATTR{idProduct}=="d035", MODE="666"
sudo udevadm control --reload-rules && sudo udevadm trigger
"""
import argparse
import usb.core
import usb.util
from time import sleep

CH_USB_VENDOR_ID    = 0x1209    # VID
CH_USB_PRODUCT_ID   = 0xd035    # PID
CH_USB_INTERFACE    = 0         # interface number
CH_USB_EP_IN        = 0x81      # endpoint for reply transfer in
CH_USB_EP_OUT       = 0x02      # endpoint for command transfer out
CH_USB_PACKET_SIZE  = 256       # packet size
CH_USB_TIMEOUT_MS   = 100       # timeout for normal USB operations

CH_CMD_REBOOT       = 0xa2
CH_STR_REBOOT       = (CH_CMD_REBOOT, 0x01, 0x00, 0x01)

# Find the device
device = usb.core.find(idVendor=CH_USB_VENDOR_ID, idProduct=CH_USB_PRODUCT_ID)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('-b', '--bootloader', help='Reboot to bootloader', action='store_true')
    args = parser.parse_args()

    if device is None:
        print("ch585 NFCA not found")
        exit(0)

    # Clear any pending data in the pipes
    try:
        device.read(CH_USB_EP_IN, CH_USB_PACKET_SIZE, 10)
    except:
        pass

    if args.bootloader:
        print('rebooting to bootloader')
        try:
            device.write(CH_USB_EP_OUT, CH_STR_REBOOT)
            sleep(.3)
        except Exception as e:
            print(f"Command sent (device may have reset already): {e}")
    else:
        print("Polling for card (Ctrl+C to exit)...")
        poll_loop()
    
    print('done')

def poll_loop():
    while True:
        try:
            # Short timeout read to check for data
            r = device.read(CH_USB_EP_IN, CH_USB_PACKET_SIZE, CH_USB_TIMEOUT_MS).tobytes()

            # Check for Heartbeat
            if r.startswith(b'nfca585'):
                pass
            else:
                # Check for ATS (Answer To Select) / RATS Response
                # ATS usually starts with length byte, but we can detect based on context
                print(f"\n[+] Card Detected! Data: {r.hex().upper()}")
                handle_card_interaction(r)
                print("[-] Interaction finished, returning to poll.")

        except usb.core.USBTimeoutError:
            continue
        except usb.core.USBError as e:
            if e.errno == 19: # No such device (unplugged)
                print("\nDevice disconnected.")
                break
            continue
        except KeyboardInterrupt:
            break

def handle_card_interaction(initial_data):
    print(f"\tRATS/ATS: {initial_data.hex(':')}")

    TOPAY = bytes([0x00, 0xA4, 0x04, 0x00, 0x0E]) + b'2PAY.SYS.DDF01' + bytes([0x00])

    try:
        print(f"\tSending 2PAY Select...")
        device.write(CH_USB_EP_OUT, TOPAY)

        # Wait longer for card response
        r = device.read(CH_USB_EP_IN, CH_USB_PACKET_SIZE, 3000).tobytes()

        if r.startswith(b'nfca585'):
            print("\t[!] Heartbeat received during transaction - Card likely lost.")
        else:
            print(f"\t2PAY Response: {r.hex(':')}")

    except usb.core.USBTimeoutError:
        print("\t[!] Card interaction timed out.")

if __name__ == '__main__':
    main()
