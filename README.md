# WP7Boot81
Windows phone 8.1 on Windows phone 7.X (unfortunatly vibecoded)

PROJECT IS COMPLETLY RENOVATED WITH A NEW APPROACH

This project aims at Porting the Windows Phone 7.X Bootloader to Windows phone 8.1 to work on a vast majority of Windows 7 Phones.

Currently done :

- Locating the bootloader - DONE
- Mapping Bootloader - DONE
- Extracting FFU Files - DONE
- Porting - Almost done (specefic issues with the kernel that requires spoofing)
- Booting - Almost done (specefic dlls that tries to locate WP 8.1 boot files that arent in the 7.1 qualcomm bootloader)
- Driver Porting - starting (drivers need to start being ported for booting)

Currently reaching : 5 billion estimated kernel instructions

Current issue : specefic dll's to windows phone 8.1 that isn't supported by the qualcomm bootloader

Be warned that when this first release it will be very unstable and may brick your device . Proceed with caution
