all : flash

TARGET:=ch585_nfca_usb
TARGET_MCU:=CH585
TARGET_MCU_PACKAGE:=CH585M

include ~/temp/CH570/ch32fun/ch32fun/ch32fun.mk

bootloader :
	./$(TARGET).py -b

flash : bootloader cv_flash
clean : cv_clean
