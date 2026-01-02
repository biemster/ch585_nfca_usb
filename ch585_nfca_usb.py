#!/usr/bin/env python
"""
requires pyusb, which should be pippable
SUBSYSTEM=="usb", ATTR{idVendor}=="1209", ATTR{idProduct}=="d035", MODE="666"
sudo udevadm control --reload-rules && sudo udevadm trigger
"""
import argparse
import usb.core
import usb.util
import itertools

CH_USB_VENDOR_ID    = 0x1209    # VID
CH_USB_PRODUCT_ID   = 0xd035    # PID
CH_USB_INTERFACE    = 0         # interface number
CH_USB_EP_IN        = 0x81      # endpoint for reply transfer in
CH_USB_EP_OUT       = 0x02      # endpoint for command transfer out
CH_USB_PACKET_SIZE  = 256       # packet size
CH_USB_TIMEOUT_MS   = 3000      # timeout for normal USB operations

CH_CMD_REBOOT       = 0xa2
CH_STR_REBOOT       = (CH_CMD_REBOOT, 0x01, 0x00, 0x01)

spinner = itertools.cycle(['-', '/', '|', '\\'])

# Find the device
device = usb.core.find(idVendor=CH_USB_VENDOR_ID, idProduct=CH_USB_PRODUCT_ID)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('-b', '--bootloader', help='Reboot to bootloader', action='store_true')
    args = parser.parse_args()

    if device is None:
        print("ch585 NFCA not found")
        exit(0)

    if args.bootloader:
        print('rebooting to bootloader')
        bootloader()
    else:
        card_interaction()
    
    print('done')

def bootloader():
    device.write(CH_USB_EP_OUT, CH_STR_REBOOT)

def card_interaction():
    if(poll_RATS()):
        select_2PAY()

def poll_RATS():
    while True:
        try:
            r = device.read(CH_USB_EP_IN, CH_USB_PACKET_SIZE, CH_USB_TIMEOUT_MS).tobytes()
            if r[:7] == b'nfca585':
                print(f'\r{r.decode("ascii")} {next(spinner)}', end='', flush=True)
            else:
                print(f'\nRATS: {r.hex(":")}')
                return r
        except usb.core.USBTimeoutError:
            pass
        except KeyboardInterrupt:
            print()
            return

def select_2PAY():
    TOPAY = bytes([0x00, 0xA4, 0x04, 0x00, 0x0E]) + b'2PAY.SYS.DDF01' + bytes([0x00])
    device.write(CH_USB_EP_OUT, TOPAY)
    r = device.read(CH_USB_EP_IN, CH_USB_PACKET_SIZE, CH_USB_TIMEOUT_MS).tobytes()
    if r[:7] == b'nfca585':
        card_interaction()
    else:
        print(f'2PAY response: {r.hex(":")}')


if __name__ == '__main__':
    main()
