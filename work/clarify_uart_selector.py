from pathlib import Path
p=Path('outputs/driver-port/uart/lumia800_uart_profile.h');s=p.read_text().replace('LUMIA800_UART1DM_DAL_DEVICE_ID','LUMIA800_UART1DM_SELECTOR_ID');p.write_text(s)
