# WP7Boot81

Current source and verified status: [STATUS.md](STATUS.md). The experimental virtual-board run reached **5,250,000,000 estimated continuation instructions**, excluding **735,924 assisted repair instructions**. A reboot-safe checkpoint was restored and verified in a fresh process. Full boot and Lumia hardware compatibility remain unverified.

## Earlier project overview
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

Latest verified counter: 4,975,266,224 estimated instructions (5B target not reached; see STATUS.md)

Current issue : specefic dll's to windows phone 8.1 that isn't supported by the qualcomm bootloader

Be warned that when this first release it will be very unstable and may brick your device . Proceed with caution
